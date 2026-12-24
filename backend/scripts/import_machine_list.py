import argparse
import re
import sys
import unicodedata
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal  # noqa: E402
from app.models.models import Category, Equipment, Supplier  # noqa: E402


CATEGORY_RULES = [
    (("laser",), "Marquage laser"),
    (("centre d'usinage",), "Centre d'usinage"),
    (("soudage",), "Soudage"),
    (("mesure", "reglage"), "Mesure et reglage"),
    (("four",), "Four industriel"),
    (("plasma",), "Decoupe plasma"),
    (("refroidissement",), "Refroidissement industriel"),
    (("etau",), "Outillage de serrage"),
    (("embarreur",), "Alimentation machine"),
    (("chariot elevateur",), "Manutention"),
    (("grinding machine",), "Rectification"),
    (("monte charge",), "Levage"),
    (("rectifieuse",), "Rectification"),
]

NON_MACHINE_DESIGNATIONS = {
    "lame de scie",
    "pieces de rechange",
}


def normalized(value):
    text = "" if value is None else str(value).strip()
    text = unicodedata.normalize("NFKD", text)
    return "".join(char for char in text if not unicodedata.combining(char)).lower()


def clean_text(value):
    if value is None:
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text or None


def equipment_code(invoice, row_number):
    invoice_code = re.sub(r"[^A-Z0-9]+", "-", str(invoice).upper()).strip("-")
    return f"MCH-{invoice_code}" if invoice_code else f"MCH-ROW-{row_number:03d}"


def category_for(designation):
    value = normalized(designation)
    for terms, category in CATEGORY_RULES:
        if all(term in value for term in terms):
            return category
    return "Machine industrielle"


def get_or_create(db, model, name):
    item = db.query(model).filter(model.name == name).first()
    if item is None:
        item = model(name=name)
        db.add(item)
        db.flush()
    return item


def read_machines(workbook_path):
    worksheet = load_workbook(workbook_path, data_only=True).active
    current_supplier = None
    seen = set()

    for row_number, row in enumerate(worksheet.iter_rows(values_only=True), 1):
        supplier = clean_text(row[1] if len(row) > 1 else None)
        invoice = clean_text(row[2] if len(row) > 2 else None)
        invoice_date = row[3] if len(row) > 3 else None
        designation = clean_text(row[4] if len(row) > 4 else None)

        if supplier and not normalized(supplier).startswith("total fournisseur"):
            current_supplier = supplier

        if (
            not designation
            or not isinstance(invoice_date, (date, datetime))
            or normalized(designation) in NON_MACHINE_DESIGNATIONS
        ):
            continue

        key = (normalized(current_supplier), normalized(invoice), normalized(designation))
        if key in seen:
            continue
        seen.add(key)

        if current_supplier == "AQ FORKLIFTS" and re.fullmatch(r"M\d+", designation):
            designation = f"Chariot elevateur {designation}"

        yield {
            "row_number": row_number,
            "supplier": current_supplier,
            "invoice": invoice,
            "invoice_date": invoice_date,
            "designation": designation,
            "category": category_for(designation),
        }


def import_machines(workbook_path, dry_run=False):
    machines = list(read_machines(workbook_path))
    created = 0
    skipped = 0

    with SessionLocal() as db:
        for machine in machines:
            code = equipment_code(machine["invoice"], machine["row_number"])
            if db.query(Equipment).filter(Equipment.equipment_id == code).first():
                skipped += 1
                continue

            supplier = (
                get_or_create(db, Supplier, machine["supplier"])
                if machine["supplier"]
                else None
            )
            category = get_or_create(db, Category, machine["category"])
            notes = f"Import Classeur1.xlsx, ligne {machine['row_number']}"
            if machine["invoice"]:
                notes += f"; facture {machine['invoice']}"

            db.add(
                Equipment(
                    equipment_id=code,
                    name=machine["designation"],
                    category_id=category.id,
                    supplier_id=supplier.id if supplier else None,
                    date_purchased=machine["invoice_date"],
                    status="Non renseigne",
                    notes=notes,
                )
            )
            created += 1

        if dry_run:
            db.rollback()
        else:
            db.commit()

    action = "Would import" if dry_run else "Imported"
    print(f"{action} {created} machines; skipped {skipped} existing machines.")
    for machine in machines:
        print(
            f"- {equipment_code(machine['invoice'], machine['row_number'])}: "
            f"{machine['designation']} [{machine['category']}]"
        )


def main():
    parser = argparse.ArgumentParser(description="Import the machine list from Excel.")
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not args.workbook.is_file():
        parser.error(f"Workbook not found: {args.workbook}")
    import_machines(args.workbook, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
