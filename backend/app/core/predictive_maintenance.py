"""Predictive maintenance scoring.

Estimates the probability that a machine will need a corrective/urgent
work order in the near future, learned from this plant's own work-order
history (RandomForest, scikit-learn) rather than hand-tuned thresholds.

The model is trained lazily from historical work orders: for each piece of
equipment we replay its history and take monthly snapshots, using only data
available *before* that snapshot date to build features, and label the
snapshot positive if a corrective/urgent order happened within the following
PREDICTION_WINDOW_DAYS. If there isn't enough history yet to train a
meaningful model, predictions fall back to a transparent statistical
heuristic until more real interventions accumulate.
"""

from datetime import datetime, timedelta
from pathlib import Path
from threading import Lock

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sqlalchemy.orm import Session, joinedload, selectinload

from ..models import models

FAILURE_TYPES = ("Corrective", "Urgente")
PREDICTION_WINDOW_DAYS = 30
SNAPSHOT_STEP_DAYS = 30
MIN_TRAINING_SAMPLES = 40
MIN_POSITIVE_SAMPLES = 5
TEST_SIZE = 0.25
FALLBACK_AGE_DAYS = 1095  # ~3 years, used when date_installed is unknown
CAP_DAYS = 3650

MODEL_PATH = Path(__file__).resolve().parent.parent / "data" / "predictive_maintenance_model.joblib"

# Feature column names are returned as opaque keys (not localized text) so the
# frontend can translate + format them per the app's active language.
_cache_lock = Lock()
_cached_bundle = None


def _snapshot_features(equipment, orders_before, as_of):
    failures = [o for o in orders_before if o.type in FAILURE_TYPES]
    preventive = [o for o in orders_before if o.type not in FAILURE_TYPES]

    age_days = (as_of - equipment.date_installed).days if equipment.date_installed else FALLBACK_AGE_DAYS

    last_order_date = max((o.scheduled_date for o in orders_before), default=None)
    days_since_last_wo = min((as_of - last_order_date).days, CAP_DAYS) if last_order_date else CAP_DAYS

    failure_dates = sorted(o.scheduled_date for o in failures if o.scheduled_date)
    days_since_last_failure = min((as_of - failure_dates[-1]).days, CAP_DAYS) if failure_dates else CAP_DAYS

    window_90 = as_of - timedelta(days=90)
    window_180 = as_of - timedelta(days=180)
    work_orders_90d = sum(1 for o in orders_before if o.scheduled_date and o.scheduled_date >= window_90)
    failures_90d = sum(1 for o in failures if o.scheduled_date and o.scheduled_date >= window_90)
    failures_180d = sum(1 for o in failures if o.scheduled_date and o.scheduled_date >= window_180)
    preventive_90d = sum(1 for o in preventive if o.scheduled_date and o.scheduled_date >= window_90)

    if len(failure_dates) >= 2:
        gaps = [(failure_dates[i + 1] - failure_dates[i]).days for i in range(len(failure_dates) - 1)]
        avg_gap = min(sum(gaps) / len(gaps), CAP_DAYS)
    else:
        avg_gap = CAP_DAYS

    checklist_values = [item for o in orders_before for item in o.checklist_items if item.pass_fail]
    fail_rate = (
        sum(1 for item in checklist_values if item.pass_fail == "Fail") / len(checklist_values)
        if checklist_values else 0.0
    )

    return {
        "age_days": age_days,
        "days_since_last_work_order": days_since_last_wo,
        "days_since_last_failure": days_since_last_failure,
        "work_orders_90d": work_orders_90d,
        "failures_90d": failures_90d,
        "failures_180d": failures_180d,
        "failures_all_time": len(failures),
        "preventive_90d": preventive_90d,
        "avg_days_between_failures": avg_gap,
        "checklist_fail_rate": fail_rate,
    }


def _build_training_frame(db: Session):
    equipments = db.query(models.Equipment).options(
        joinedload(models.Equipment.category),
        selectinload(models.Equipment.work_orders).selectinload(models.WorkOrder.checklist_items),
    ).all()
    rows, labels = [], []
    for equipment in equipments:
        orders = sorted((o for o in equipment.work_orders if o.scheduled_date), key=lambda o: o.scheduled_date)
        if len(orders) < 3:
            continue
        cursor = orders[0].scheduled_date + timedelta(days=SNAPSHOT_STEP_DAYS)
        end = orders[-1].scheduled_date
        category_name = equipment.category.name if equipment.category else "unknown"
        while cursor <= end - timedelta(days=PREDICTION_WINDOW_DAYS):
            orders_before = [o for o in orders if o.scheduled_date < cursor]
            if orders_before:
                window_end = cursor + timedelta(days=PREDICTION_WINDOW_DAYS)
                label = any(o.type in FAILURE_TYPES and cursor <= o.scheduled_date < window_end for o in orders)
                features = _snapshot_features(equipment, orders_before, cursor)
                features["category"] = category_name
                rows.append(features)
                labels.append(int(label))
            cursor += timedelta(days=SNAPSHOT_STEP_DAYS)
    return pd.DataFrame(rows), pd.Series(labels, dtype=int)


def _evaluate(encoded, labels):
    """Score generalization on a stratified hold-out split before the final
    model is refit on the full dataset. Training data is scarce, so this is a
    throwaway evaluation model, not the one that gets deployed -- but the
    metrics it reports never touch data the eval model was fit on.
    """
    if labels.sum() < 2 or (len(labels) - labels.sum()) < 2:
        return None
    try:
        x_train, x_test, y_train, y_test = train_test_split(
            encoded, labels, test_size=TEST_SIZE, random_state=42, stratify=labels,
        )
    except ValueError:
        return None

    eval_model = RandomForestClassifier(
        n_estimators=200, max_depth=6, min_samples_leaf=3,
        class_weight="balanced", random_state=42,
    )
    eval_model.fit(x_train, y_train)
    y_pred = eval_model.predict(x_test)
    classes = list(eval_model.classes_)

    metrics = {
        "accuracy": round(accuracy_score(y_test, y_pred), 3),
        "precision": round(precision_score(y_test, y_pred, zero_division=0), 3),
        "recall": round(recall_score(y_test, y_pred, zero_division=0), 3),
        "f1": round(f1_score(y_test, y_pred, zero_division=0), 3),
        "test_samples": len(y_test),
        "test_positive": int(y_test.sum()),
    }
    if 1 in classes and y_test.nunique() > 1:
        y_proba = eval_model.predict_proba(x_test)[:, classes.index(1)]
        metrics["roc_auc"] = round(roc_auc_score(y_test, y_proba), 3)
    return metrics


def _train(db: Session):
    features, labels = _build_training_frame(db)
    if len(features) < MIN_TRAINING_SAMPLES or labels.sum() < MIN_POSITIVE_SAMPLES:
        return None

    encoded = pd.get_dummies(features, columns=["category"], prefix="cat")
    metrics = _evaluate(encoded, labels)

    model = RandomForestClassifier(
        n_estimators=200, max_depth=6, min_samples_leaf=3,
        class_weight="balanced", random_state=42,
    )
    model.fit(encoded, labels)

    bundle = {
        "model": model,
        "columns": list(encoded.columns),
        "trained_at": datetime.utcnow(),
        "n_samples": len(encoded),
        "n_positive": int(labels.sum()),
        "metrics": metrics,
    }
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, MODEL_PATH)
    return bundle


def _get_model(db: Session, force_retrain=False):
    global _cached_bundle
    with _cache_lock:
        if _cached_bundle is None and not force_retrain and MODEL_PATH.exists():
            try:
                _cached_bundle = joblib.load(MODEL_PATH)
            except Exception:
                _cached_bundle = None
        if _cached_bundle is None or force_retrain:
            _cached_bundle = _train(db)
        return _cached_bundle


def _risk_level(score):
    if score < 15:
        return "Faible", "excellent"
    if score < 40:
        return "Modérée", "bon"
    if score < 70:
        return "Élevée", "a_surveiller"
    return "Critique", "critique"


def _top_factors(model, encoded_row, raw_features, top_n=3):
    ranked = sorted(zip(encoded_row.columns, model.feature_importances_), key=lambda pair: pair[1], reverse=True)
    factors = []
    for column, importance in ranked:
        if importance <= 0 or column.startswith("cat_"):
            continue
        factors.append({"key": column, "value": raw_features.get(column)})
        if len(factors) >= top_n:
            break
    return factors


def _heuristic_score_and_factors(features):
    score = 8.0
    score += min(40, features["failures_all_time"] * 10)
    score += min(20, features["failures_90d"] * 15)
    if features["avg_days_between_failures"] < CAP_DAYS and features["days_since_last_failure"] >= features["avg_days_between_failures"] * 0.8:
        score += 20
    score += min(15, features["checklist_fail_rate"] * 100)
    score = max(0.0, min(100.0, score))

    factors = []
    if features["failures_all_time"]:
        factors.append({"key": "failures_all_time", "value": features["failures_all_time"]})
    if features["days_since_last_failure"] < CAP_DAYS:
        factors.append({"key": "days_since_last_failure", "value": features["days_since_last_failure"]})
    if features["checklist_fail_rate"] > 0:
        factors.append({"key": "checklist_fail_rate", "value": round(features["checklist_fail_rate"] * 100, 1)})
    return score, factors


def predict_for_equipment(db: Session, equipment: models.Equipment) -> dict:
    now = datetime.utcnow()
    orders_before = sorted(
        (o for o in equipment.work_orders if o.scheduled_date and o.scheduled_date <= now),
        key=lambda o: o.scheduled_date,
    )
    features = _snapshot_features(equipment, orders_before, now)
    bundle = _get_model(db)

    if bundle is None:
        score, factors = _heuristic_score_and_factors(features)
        basis, n_samples = "heuristic", 0
    else:
        category_name = equipment.category.name if equipment.category else "unknown"
        frame = pd.DataFrame([{**features, "category": category_name}])
        encoded = pd.get_dummies(frame, columns=["category"], prefix="cat").reindex(columns=bundle["columns"], fill_value=0)
        classes = list(bundle["model"].classes_)
        proba = bundle["model"].predict_proba(encoded)[0]
        score = float(proba[classes.index(1)]) * 100.0 if 1 in classes else 0.0
        basis, n_samples = "ml_model", bundle["n_samples"]
        factors = _top_factors(bundle["model"], encoded, features)

    label, css_class = _risk_level(score)
    return {
        "equipment_id": equipment.id,
        "risk_score": round(score, 1),
        "risk_level": label,
        "risk_class": css_class,
        "basis": basis,
        "trained_on_samples": n_samples,
        "prediction_window_days": PREDICTION_WINDOW_DAYS,
        "top_factors": factors,
    }


def get_model_info(db: Session) -> dict:
    """Global status of the predictive model, for an admin/methodology view."""
    bundle = _get_model(db)
    if bundle is None:
        return {"basis": "heuristic", "trained_at": None, "n_samples": 0, "n_positive": 0, "metrics": None}
    return {
        "basis": "ml_model",
        "trained_at": bundle["trained_at"].isoformat(),
        "n_samples": bundle["n_samples"],
        "n_positive": bundle["n_positive"],
        "metrics": bundle.get("metrics"),
    }


def rank_equipment_by_risk(db: Session, limit: int = 5) -> list[dict]:
    """Fleet-wide risk ranking, for "which machines need attention" queries."""
    equipments = db.query(models.Equipment).options(
        joinedload(models.Equipment.category),
        selectinload(models.Equipment.work_orders).selectinload(models.WorkOrder.checklist_items),
    ).all()
    ranked = []
    for equipment in equipments:
        prediction = predict_for_equipment(db, equipment)
        ranked.append({
            "equipment_id": equipment.id,
            "equipment_code": equipment.equipment_id,
            "equipment_name": equipment.name,
            "status": equipment.status,
            "risk_score": prediction["risk_score"],
            "risk_level": prediction["risk_level"],
            "risk_class": prediction["risk_class"],
        })
    ranked.sort(key=lambda item: item["risk_score"], reverse=True)
    return ranked[:limit]
