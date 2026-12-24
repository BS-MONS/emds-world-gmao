import argparse
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal  # noqa: E402
from app.models.models import Category, Equipment, MaintenancePlan  # noqa: E402


EQUIPMENT_CODES = {
    "cmx1100": "MCH-310-69503152",
    "cmx600": "MCH-310-69503135",
    "vf2": "CHK-HAAS-VF2",
    "st20": "CHK-HAAS-ST20",
    "graziano": "CHK-GRAZIANO",
    "biglia": "CHK-BIGLIA",
    "robot fil": "CHK-ROBOT-FIL",
    "perceuse edm": "CHK-PERCEUSE-EDM",
    "rectifieuse planne": "MCH-KST190521",
    "proto truck": "CHK-PROTOTRACK",
    "perceuse": "CHK-PERCEUSE",
    "tour tos": "CHK-TOUR-TOS",
    "taraudeuse tiger": "CHK-TARAUDEUSE",
    "fraiseuse": "CHK-FRAISEUSE",
    "marquage laser": "MCH-XTEW20180108",
    "frettage": "CHK-FREITAGE-2",
    "banc de mesure zoler": "MCH-19430386",
    "poste de soudure 1": "MCH-FA181003",
    "poste de soudure 2": "MCH-02907-18",
    "poste de soudure 3": "CHK-POSTE-DE-SOUDURE-3",
    "scie a ruban": "CHK-SCIE-A-RUBAN",
    "four de peinture electron": "MCH-IHZ2019000000074",
    "four de peinture emds": "MCH-078563",
    "pistolet de poudrage 1": "CHK-PISTOLET-DE-POUDRAGE",
    "plasma hugong": "MCH-B9097-19-11",
    "sableuse guyson": "CHK-SABLEUSE-GYSON",
    "serveur": "CHK-SERVEUR",
    "compresseur atlas copco": "CHK-ATLAS-COPCO",
    "compresseur kaizer": "CHK-COM-KAESER",
    "monte charge": "MCH-19136",
    "nacelle genie": "CHK-NACELLE-GENIE",
    "nacelle manitou": "CHK-NACELLE-MANITOU",
}

CODE_LABELS = {
    "MPM": "Maintenance preventive mensuelle",
    "MPT": "Maintenance preventive trimestrielle",
    "MPS": "Maintenance preventive semestrielle",
    "MPA": "Maintenance preventive annuelle",
    "MPDT": "Maintenance predictive trimestrielle",
    "MPDS": "Maintenance predictive semestrielle",
    "MPDA": "Maintenance predictive annuelle",
    "MPST": "Maintenance preventive speciale",
}


def normalize_key(value):
    if value is None:
        return ""
    text = " ".join(str(value).split())
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char)).lower()
    return re.sub(r"[^a-z0-9]", "", text)


def normalized(value):
    text = "" if value is None else " ".join(str(value).split())
    text = unicodedata.normalize("NFKD", text)
    return "".join(char for char in text if not unicodedata.combining(char)).lower()


def clean(value):
    return " ".join(str(value).split()).strip() if value is not None else ""


def equipment_code(sheet_name):
    slug = re.sub(r"[^A-Z0-9]+", "-", normalized(sheet_name).upper()).strip("-")
    return f"PLAN-{slug}"[:50].rstrip("-")


EQUIPMENT_CODES_NORMALIZED = {normalize_key(k): v for k, v in EQUIPMENT_CODES.items()}


def extract_year(worksheet):
    # First pass: look for specific patterns like "20XX weeks"
    for row in worksheet.iter_rows(values_only=True):
        for value in row:
            if isinstance(value, str):
                match = re.search(r"\b(20\d{2})\s*weeks", value, re.IGNORECASE)
                if match:
                    return int(match.group(1))

    # Second pass: look for any 4-digit number starting with 20
    for row in worksheet.iter_rows(values_only=True):
        for value in row:
            if isinstance(value, str):
                match = re.search(r"\b(20\d{2})\b", value)
                if match:
                    return int(match.group(1))
            elif isinstance(value, (int, float)) and 2000 <= int(value) <= 2100:
                return int(value)

    # Fallback to current year
    return datetime.now().year


def extract_events(worksheet):
    events = []
    for row_number in range(1, worksheet.max_row + 1):
        row = [worksheet.cell(row_number, col).value for col in range(1, worksheet.max_column + 1)]
        action_col = next(
            (index + 1 for index, value in enumerate(row) if normalized(value) == "action"),
            None,
        )
        if not action_col:
            continue

        week_columns = {}
        for col in range(action_col + 1, worksheet.max_column + 1):
            week = worksheet.cell(row_number, col).value
            if week is not None:
                if isinstance(week, (int, float)):
                    w_num = int(week)
                    if 1 <= w_num <= 53:
                        week_columns[col] = w_num
                else:
                    # Clean and parse string (e.g. W01, Semaine 1, S1)
                    s = normalized(week)
                    s = re.sub(r"^(week|wk|w|semaine|s)\s*", "", s)
                    try:
                        w_num = int(float(s))
                        if 1 <= w_num <= 53:
                            week_columns[col] = w_num
                    except ValueError:
                        pass

        for data_row in range(row_number + 1, min(row_number + 3, worksheet.max_row) + 1):
            maintenance_type = clean(worksheet.cell(data_row, action_col).value)
            if normalized(maintenance_type) not in {"preventif", "predictif"}:
                continue
            for col, week in week_columns.items():
                code = clean(worksheet.cell(data_row, col).value).upper()
                if re.fullmatch(r"MP[A-Z]+", code):
                    events.append(
                        {
                            "week": week,
                            "maintenance_type": maintenance_type,
                            "code": code,
                            "label": CODE_LABELS.get(code, code),
                        }
                    )
    return events


def read_schedules(workbook_path):
    workbook = load_workbook(workbook_path, data_only=True)
    for worksheet in workbook.worksheets:
        events = extract_events(worksheet)
        if events:
            yield {
                "sheet": clean(worksheet.title),
                "key": normalized(worksheet.title),
                "source_year": extract_year(worksheet),
                "events": events,
            }


def get_or_create_category(db, name):
    category = db.query(Category).filter(Category.name == name).first()
    if category is None:
        category = Category(name=name)
        db.add(category)
        db.flush()
    return category


def get_or_create_equipment(db, schedule):
    sheet_key = normalize_key(schedule["sheet"])
    known_code = EQUIPMENT_CODES_NORMALIZED.get(sheet_key)
    if known_code:
        equipment = db.query(Equipment).filter(Equipment.equipment_id == known_code).first()
        if equipment:
            print(f"INFO: Matched sheet '{schedule['sheet']}' to known equipment '{equipment.name}' ({known_code})")
            return equipment, False

    code = equipment_code(schedule["sheet"])
    equipment = db.query(Equipment).filter(Equipment.equipment_id == code).first()
    if equipment:
        print(f"INFO: Matched sheet '{schedule['sheet']}' to equipment by generated code '{code}'")
        return equipment, False

    category_name = "Infrastructure informatique" if re.fullmatch(r"pc\d+", schedule["key"]) else "Machine industrielle"
    category = get_or_create_category(db, category_name)
    equipment = Equipment(
        equipment_id=code,
        name=schedule["sheet"],
        category_id=category.id,
        status="Non renseigne",
        notes=f"Cree depuis la feuille '{schedule['sheet']}' du planning annuel.",
    )
    db.add(equipment)
    db.flush()
    print(f"INFO: Created new equipment '{equipment.name}' with generated code '{code}'")
    return equipment, True


def import_planning(workbook_path, dry_run=False, force=False):
    schedules = list(read_schedules(workbook_path))
    created_equipment = 0
    created_plans = 0
    updated_plans = 0
    skipped_plans = 0
    imported_events = 0
    next_year = datetime.now().year + 1

    with SessionLocal() as db:
        for schedule in schedules:
            equipment, was_created = get_or_create_equipment(db, schedule)
            created_equipment += int(was_created)
            title = f"Planning annuel preventif et predictif ({schedule['source_year']})"
            existing = db.query(MaintenancePlan).filter(
                MaintenancePlan.equipment_id == equipment.id,
                MaintenancePlan.title == title,
            ).first()

            payload = {
                "source": workbook_path.name,
                "sheet": schedule["sheet"],
                "source_year": schedule["source_year"],
                "recurring_annually": True,
                "events": schedule["events"],
            }
            new_checklist = json.dumps(payload, ensure_ascii=False)

            if existing:
                if force:
                    if existing.checklist_template != new_checklist:
                        existing.checklist_template = new_checklist
                        existing.next_due = datetime(next_year, 1, 1)
                        updated_plans += 1
                        print(f"INFO: Updated existing plan for equipment '{equipment.name}' ({equipment.equipment_id})")
                    else:
                        skipped_plans += 1
                        print(f"INFO: Skipped identical existing plan for equipment '{equipment.name}' ({equipment.equipment_id})")
                else:
                    skipped_plans += 1
                    print(f"INFO: Skipped existing plan for equipment '{equipment.name}' ({equipment.equipment_id}) (use --force to update)")
                continue

            db.add(
                MaintenancePlan(
                    equipment_id=equipment.id,
                    title=title,
                    interval_days=365,
                    next_due=datetime(next_year, 1, 1),
                    checklist_template=new_checklist,
                )
            )
            created_plans += 1
            imported_events += len(schedule["events"])
            print(f"INFO: Created new plan for equipment '{equipment.name}' ({equipment.equipment_id}) with {len(schedule['events'])} events")

        if dry_run:
            db.rollback()
        else:
            db.commit()

    verb = "Would create" if dry_run else "Created"
    print(
        f"{verb} {created_plans} annual plans with {imported_events} week assignments; "
        f"Updated {updated_plans} plans; "
        f"{created_equipment} new equipment records; skipped {skipped_plans} existing plans."
    )


def main():
    parser = argparse.ArgumentParser(description="Import annual machine maintenance planning.")
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", "-f", action="store_true", help="Overwrite existing maintenance plans if they differ.")
    args = parser.parse_args()
    if not args.workbook.is_file():
        parser.error(f"Workbook not found: {args.workbook}")
    import_planning(args.workbook, dry_run=args.dry_run, force=args.force)


if __name__ == "__main__":
    main()
