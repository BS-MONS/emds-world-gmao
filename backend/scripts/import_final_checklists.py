import argparse
import json
import re
import sys
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from openpyxl import load_workbook

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal  # noqa: E402
from app.models.models import Category, Equipment, MaintenancePlan  # noqa: E402


EQUIPMENT_MATCHES = {
    "cmx1100": "MCH-310-69503152",
    "eco mill 600": "MCH-310-69503135",
    "rectifieuse planne (2)": "MCH-KST190521",
    "marquage laser (2)": "MCH-XTEW20180108",
    "banc de mesure": "MCH-19430386",
    "rectifieuse cylindrique": "MCH-05319",
    "monte charge": "MCH-19136",
    "chariot 1500": "MCH-000538977",
    "poste de soudure (1)": "MCH-FA181003",
    "poste de soudure 2": "MCH-02907-18",
    "four electron": "MCH-IHZ2019000000074",
    "four emds": "MCH-078563",
    "check list plasma": "MCH-B9097-19-11",
}

DISPLAY_NAMES = {
    "cmx1100": "Centre d'usinage CMX 1100 V",
    "eco mill 600": "Centre d'usinage CMX 600 V",
    "rectifieuse planne (2)": "Rectifieuse plane",
    "marquage laser (2)": "Machine de marquage laser",
    "freitage (2)": "Machine de frettage",
    "poste de soudure (1)": "Poste de soudure 1",
    "check list plasma": "Table de coupe plasma",
}

CATEGORY_RULES = [
    (("cmx", "mill", "haas", "fraiseuse", "prototrack"), "Usinage"),
    (("tour", "graziano", "biglia"), "Tournage"),
    (("rectifieuse",), "Rectification"),
    (("perceuse",), "Percage"),
    (("soudure", "robot fil"), "Soudage"),
    (("four",), "Four industriel"),
    (("chariot", "nacelle", "crane", "monte charge"), "Manutention et levage"),
    (("plasma", "scie", "plieuse"), "Decoupe et formage"),
    (("presse",), "Presse industrielle"),
    (("comp", "atlas copco"), "Air comprime"),
    (("tgbt",), "Installation electrique"),
    (("pistolet", "sableuse"), "Traitement de surface"),
    (("serveur",), "Infrastructure informatique"),
    (("laser",), "Marquage laser"),
    (("mesure",), "Mesure et reglage"),
    (("freitage",), "Assemblage"),
]


def normalized(value):
    text = "" if value is None else " ".join(str(value).split())
    text = unicodedata.normalize("NFKD", text)
    return "".join(char for char in text if not unicodedata.combining(char)).lower()


def clean(value):
    return " ".join(str(value).split()).strip() if value is not None else ""


def equipment_code(sheet_name):
    slug = re.sub(r"[^A-Z0-9]+", "-", normalized(sheet_name).upper()).strip("-")
    return f"CHK-{slug}"[:50].rstrip("-")


def category_for(sheet_name):
    value = normalized(sheet_name)
    for terms, category in CATEGORY_RULES:
        if any(term in value for term in terms):
            return category
    return "Machine industrielle"


def frequency_for(title):
    title = normalized(title)
    if "quarterly" in title:
        return "Trimestrielle", 90
    if "weekly" in title:
        return "Hebdomadaire", 7
    if "yearly" in title or "annual" in title:
        return "Annuelle", 365
    return "Mensuelle", 30


def find_header_title(worksheet):
    for row in worksheet.iter_rows(min_row=1, max_row=min(5, worksheet.max_row), values_only=True):
        for value in row:
            if isinstance(value, str) and "check list" in value.lower():
                return clean(value)
    return ""


def extract_first_checklist(worksheet):
    for header_row in range(1, worksheet.max_row + 1):
        values = [worksheet.cell(header_row, col).value for col in range(1, worksheet.max_column + 1)]
        item_col = next(
            (index + 1 for index, value in enumerate(values) if normalized(value) == "items"),
            None,
        )
        action_col = next(
            (index + 1 for index, value in enumerate(values) if normalized(value) == "action"),
            None,
        )
        tools_col = next(
            (index + 1 for index, value in enumerate(values) if normalized(value) in {"tools", "outillage"}),
            None,
        )
        if not item_col or not action_col:
            continue

        items = []
        for row_number in range(header_row + 1, worksheet.max_row + 1):
            item_number = worksheet.cell(row_number, item_col).value
            if not isinstance(item_number, (int, float)):
                break
            description = clean(worksheet.cell(row_number, action_col).value)
            if not description:
                continue
            tools = clean(worksheet.cell(row_number, tools_col).value) if tools_col else ""
            items.append(
                {
                    "position": int(item_number),
                    "description": description,
                    "tools": tools or None,
                    "type": "checkbox",
                }
            )
        return items
    return []


def read_templates(workbook_path):
    workbook = load_workbook(workbook_path, data_only=True)
    for worksheet in workbook.worksheets:
        if normalized(worksheet.title) in {"pmmp (2)", "feuil1"}:
            continue
        header_title = find_header_title(worksheet)
        items = extract_first_checklist(worksheet)
        if not header_title or not items:
            continue
        frequency, interval_days = frequency_for(header_title)
        yield {
            "sheet": clean(worksheet.title),
            "key": normalized(worksheet.title),
            "frequency": frequency,
            "interval_days": interval_days,
            "items": items,
        }


def get_or_create_category(db, name):
    category = db.query(Category).filter(Category.name == name).first()
    if category is None:
        category = Category(name=name)
        db.add(category)
        db.flush()
    return category


def get_or_create_equipment(db, template):
    existing_code = EQUIPMENT_MATCHES.get(template["key"])
    if existing_code:
        equipment = db.query(Equipment).filter(Equipment.equipment_id == existing_code).first()
        if equipment:
            return equipment, False

    code = equipment_code(template["sheet"])
    equipment = db.query(Equipment).filter(Equipment.equipment_id == code).first()
    if equipment:
        return equipment, False

    category = get_or_create_category(db, category_for(template["sheet"]))
    name = DISPLAY_NAMES.get(template["key"], template["sheet"])
    equipment = Equipment(
        equipment_id=code,
        name=name,
        category_id=category.id,
        status="Non renseigne",
        notes=f"Cree depuis la feuille '{template['sheet']}' du fichier check list fINNALE.",
    )
    db.add(equipment)
    db.flush()
    return equipment, True


def import_checklists(workbook_path, dry_run=False):
    templates = list(read_templates(workbook_path))
    created_equipment = 0
    created_plans = 0
    skipped_plans = 0
    total_actions = 0

    with SessionLocal() as db:
        for template in templates:
            equipment, was_created = get_or_create_equipment(db, template)
            created_equipment += int(was_created)
            title = f"Maintenance preventive {template['frequency'].lower()}"
            existing = db.query(MaintenancePlan).filter(
                MaintenancePlan.equipment_id == equipment.id,
                MaintenancePlan.title == title,
            ).first()
            if existing:
                skipped_plans += 1
                continue

            payload = {
                "source": workbook_path.name,
                "sheet": template["sheet"],
                "items": template["items"],
            }
            db.add(
                MaintenancePlan(
                    equipment_id=equipment.id,
                    title=title,
                    interval_days=template["interval_days"],
                    next_due=datetime.now() + timedelta(days=template["interval_days"]),
                    checklist_template=json.dumps(payload, ensure_ascii=False),
                )
            )
            created_plans += 1
            total_actions += len(template["items"])

        if dry_run:
            db.rollback()
        else:
            db.commit()

    verb = "Would create" if dry_run else "Created"
    print(
        f"{verb} {created_plans} maintenance plans with {total_actions} actions; "
        f"{created_equipment} new equipment records; skipped {skipped_plans} existing plans."
    )


def main():
    parser = argparse.ArgumentParser(description="Import final preventive-maintenance checklists.")
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not args.workbook.is_file():
        parser.error(f"Workbook not found: {args.workbook}")
    import_checklists(args.workbook, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
