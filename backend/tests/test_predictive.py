from conftest import auth_headers


def test_equipment_risk_smoke(client, tech_token):
    equipments = client.get("/api/equipments/", headers=auth_headers(tech_token)).json()
    assert equipments
    eq_id = equipments[0]["id"]

    response = client.get(f"/api/predictive/equipment/{eq_id}", headers=auth_headers(tech_token))
    assert response.status_code == 200
    body = response.json()
    assert 0 <= body["risk_score"] <= 100
    assert body["risk_level"] in ("Faible", "Modérée", "Élevée", "Critique")
    assert body["basis"] in ("ml_model", "heuristic")
    assert isinstance(body["top_factors"], list)


def test_equipment_risk_not_found(client, tech_token):
    response = client.get("/api/predictive/equipment/999999", headers=auth_headers(tech_token))
    assert response.status_code == 404


def test_at_risk_ranking_smoke(client, tech_token):
    response = client.get("/api/predictive/at-risk?limit=3", headers=auth_headers(tech_token))
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, list)
    assert len(body) <= 3
    if len(body) > 1:
        assert body[0]["risk_score"] >= body[-1]["risk_score"]
    for item in body:
        assert "equipment_code" in item and "equipment_name" in item


def test_model_info_smoke(client, tech_token):
    response = client.get("/api/predictive/model-info", headers=auth_headers(tech_token))
    assert response.status_code == 200
    body = response.json()
    assert body["basis"] in ("ml_model", "heuristic")
    if body["basis"] == "ml_model":
        assert body["n_samples"] >= 0
        if body["metrics"]:
            for key in ("accuracy", "precision", "recall", "f1"):
                assert 0 <= body["metrics"][key] <= 1


def test_sync_system_notifications_creates_predictive_risk_alert(client, monkeypatch):
    import app.main as app_main
    from app.core.database import SessionLocal
    from app.models import models

    db = SessionLocal()
    try:
        equipment = models.Equipment(equipment_id="TEST-PRED-001", name="Test Predictive Risk Machine")
        db.add(equipment)
        db.commit()
        db.refresh(equipment)

        def fake_predict(db_arg, eq):
            return {
                "equipment_id": eq.id, "risk_score": 91.0, "risk_level": "Critique",
                "risk_class": "critique", "basis": "heuristic", "trained_on_samples": 0,
                "prediction_window_days": 30, "top_factors": [],
            }

        monkeypatch.setattr(app_main.predictive_maintenance, "predict_for_equipment", fake_predict)

        expected_message = f"Risque de panne critique détecté : {equipment.name} ({equipment.equipment_id})."

        app_main.sync_system_notifications(db)
        matches = db.query(models.Notification).filter(models.Notification.message == expected_message).all()
        assert len(matches) == 1
        assert matches[0].type == "predictive_risk"

        # A second sweep must not duplicate the alert while the risk level is unchanged.
        app_main.sync_system_notifications(db)
        matches_again = db.query(models.Notification).filter(models.Notification.message == expected_message).all()
        assert len(matches_again) == 1
    finally:
        db.close()
