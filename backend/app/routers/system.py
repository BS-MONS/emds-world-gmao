from io import BytesIO
from io import StringIO
from datetime import datetime
from pathlib import Path
import base64
import csv
import json
from html import escape

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from ..core.auth import admin_or_manager, get_current_user
from ..core.database import get_db
from ..models import models


router = APIRouter(tags=["system"])


@router.get("/reports/equipments/{equipment_id}/blank-checklist.pdf")
def blank_equipment_checklist_pdf(
    equipment_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    equipment = db.get(models.Equipment, equipment_id)
    if not equipment:
        raise HTTPException(status_code=404, detail="Equipement non trouve")

    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, rightMargin=34, leftMargin=34, topMargin=34, bottomMargin=34)
    styles = getSampleStyleSheet()
    title = ParagraphStyle("ChecklistTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18, textColor=colors.HexColor("#0f172a"), spaceAfter=8)
    subtitle = ParagraphStyle("ChecklistMeta", parent=styles["BodyText"], fontSize=9, textColor=colors.HexColor("#64748b"), leading=14)
    plan_title = ParagraphStyle("PlanTitle", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11, textColor=colors.HexColor("#0891b2"), spaceBefore=14, spaceAfter=7)
    body = ParagraphStyle("ChecklistBody", parent=styles["BodyText"], fontSize=9, leading=12)

    story = [
        Paragraph("CHECKLIST DE MAINTENANCE", title),
        Paragraph(f"<b>Machine :</b> {escape(equipment.equipment_id)} - {escape(equipment.name)}", subtitle),
        Paragraph(f"<b>Date :</b> ____ / ____ / ______ &nbsp;&nbsp;&nbsp; <b>Technicien :</b> ______________________________", subtitle),
        Spacer(1, 10),
    ]

    has_items = False
    for plan in equipment.maintenance_plans:
        payload = {}
        if plan.checklist_template:
            try:
                payload = json.loads(plan.checklist_template)
            except (TypeError, json.JSONDecodeError):
                payload = {"items": [{"description": line} for line in plan.checklist_template.splitlines() if line.strip()]}
        items = payload.get("items", [])
        if not items:
            continue
        has_items = True
        story.append(Paragraph(escape(plan.title), plan_title))
        rows = [["Conforme", "Non conforme", "Point de controle", "Valeur / observation"]]
        for item in items:
            description = escape(str(item.get("description", "")))
            tools = item.get("tools")
            if tools:
                description += f"<br/><font color='#64748b' size='7'>Outils : {escape(str(tools))}</font>"
            rows.append(["[  ]", "[  ]", Paragraph(description, body), ""])
        table = Table(rows, repeatRows=1, colWidths=[55, 72, 246, 120], rowHeights=[28] + [38] * len(items))
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0891b2")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ALIGN", (0, 0), (1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("GRID", (0, 0), (-1, -1), .5, colors.HexColor("#cbd5e1")),
            ("BACKGROUND", (0, 1), (-1, -1), colors.white),
            ("LEFTPADDING", (2, 1), (-1, -1), 7),
        ]))
        story.extend([table, Spacer(1, 5)])

    if not has_items:
        story.append(Paragraph("Aucun point de controle n'est configure pour cette machine.", body))
    story.extend([
        Spacer(1, 18),
        Paragraph("<b>Observations generales :</b>", body),
        Spacer(1, 45),
        Paragraph("Signature technicien : ____________________________ &nbsp;&nbsp;&nbsp; Signature responsable : ____________________________", subtitle),
    ])
    document.build(story)
    output.seek(0)
    filename = f"checklist_vide_{equipment.equipment_id}.pdf"
    return StreamingResponse(output, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/reports/work-orders/{work_order_id}/blank-checklist.pdf")
def blank_work_order_checklist_pdf(
    work_order_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    order = db.get(models.WorkOrder, work_order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Intervention non trouvee")

    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, rightMargin=34, leftMargin=34, topMargin=34, bottomMargin=34)
    styles = getSampleStyleSheet()
    title = ParagraphStyle("WorkChecklistTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18, textColor=colors.HexColor("#0f172a"), spaceAfter=8)
    meta = ParagraphStyle("WorkChecklistMeta", parent=styles["BodyText"], fontSize=9, textColor=colors.HexColor("#64748b"), leading=14)
    body = ParagraphStyle("WorkChecklistBody", parent=styles["BodyText"], fontSize=9, leading=12)
    equipment = order.equipment
    story = [
        Paragraph("CHECKLIST DE CONTROLE TERRAIN", title),
        Paragraph(f"<b>Intervention :</b> #{order.id} - {escape(order.title)}", meta),
        Paragraph(f"<b>Machine :</b> {escape(equipment.equipment_id if equipment else '')} - {escape(equipment.name if equipment else '')}", meta),
        Paragraph(f"<b>Date :</b> ____ / ____ / ______ &nbsp;&nbsp;&nbsp; <b>Technicien :</b> ______________________________", meta),
        Spacer(1, 14),
    ]
    items = [item for item in order.checklist_items if item.type != "signature"]
    rows = [["Conforme", "Non conforme", "Point de controle", "Valeur / observation"]]
    for item in items:
        rows.append(["[  ]", "[  ]", Paragraph(escape(item.description or ""), body), ""])
    if not items:
        rows.append(["[  ]", "[  ]", Paragraph("Point de controle", body), ""])
    table = Table(rows, repeatRows=1, colWidths=[55, 72, 246, 120], rowHeights=[28] + [40] * (len(rows) - 1))
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0891b2")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (0, 0), (1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), .5, colors.HexColor("#cbd5e1")),
        ("LEFTPADDING", (2, 1), (-1, -1), 7),
    ]))
    story.extend([table, Spacer(1, 18), Paragraph("<b>Observations generales :</b>", body), Spacer(1, 50), Paragraph("Nom et signature du technicien : _________________________________________________", meta)])
    document.build(story)
    output.seek(0)
    filename = f"checklist_vide_intervention_{order.id}.pdf"
    return StreamingResponse(output, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"'})


def _signature_image(signature_data: str | None, width: int = 190, height: int = 58):
    if not signature_data:
        return Paragraph("<font color='#94a3b8'>Signature non disponible</font>", getSampleStyleSheet()["BodyText"])

    try:
        encoded = signature_data.split(",", 1)[1] if "," in signature_data else signature_data
        image_bytes = BytesIO(base64.b64decode(encoded))
        signature = Image(image_bytes, width=width, height=height)
        signature.hAlign = "LEFT"
        return signature
    except Exception:
        return Paragraph("<font color='#94a3b8'>Signature illisible</font>", getSampleStyleSheet()["BodyText"])


UPLOADS_ROOT = Path(__file__).resolve().parents[2] / "uploads"


def _stored_image(file_url: str | None, width: int, height: int):
    """Load an uploaded photo (stored under /uploads/...) as a reportlab Image, if it exists on disk."""
    if not file_url:
        return None
    path = (UPLOADS_ROOT / file_url.lstrip("/").removeprefix("uploads/")).resolve()
    if UPLOADS_ROOT.resolve() not in path.parents:
        return None
    if not path.is_file():
        return None
    try:
        image = Image(str(path), width=width, height=height, kind="proportional")
        image.hAlign = "CENTER"
        return image
    except Exception:
        return None


@router.get("/search")
def global_search(
    q: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    term = q.strip()
    if len(term) < 2:
        return []
    pattern = f"%{term}%"
    results = []
    for equipment in db.query(models.Equipment).filter(or_(
        models.Equipment.name.ilike(pattern),
        models.Equipment.equipment_id.ilike(pattern),
        models.Equipment.serial_number.ilike(pattern),
        models.Equipment.qr_code.ilike(pattern),
        models.Equipment.barcode.ilike(pattern),
    )).limit(8):
        results.append({"type": "equipment", "id": equipment.id, "code": equipment.equipment_id, "title": equipment.name, "subtitle": equipment.serial_number or equipment.status})
    for part in db.query(models.SparePart).filter(or_(models.SparePart.name.ilike(pattern), models.SparePart.code.ilike(pattern))).limit(6):
        results.append({"type": "part", "id": part.id, "code": part.code, "title": part.name, "subtitle": f"Stock: {part.quantity}"})
    for supplier in db.query(models.Supplier).filter(models.Supplier.name.ilike(pattern)).limit(6):
        results.append({"type": "supplier", "id": supplier.id, "code": None, "title": supplier.name, "subtitle": supplier.contact_name or supplier.email})
    for user in db.query(models.User).filter(or_(models.User.full_name.ilike(pattern), models.User.username.ilike(pattern))).limit(6):
        results.append({"type": "technician", "id": user.id, "code": user.username, "title": user.full_name, "subtitle": user.role.name if user.role else None})
    return results[:20]


def workbook_response(workbook, filename):
    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def csv_response(rows, filename):
    output = StringIO()
    writer = csv.writer(output)
    writer.writerows(rows)
    data = output.getvalue().encode("utf-8-sig")
    return StreamingResponse(
        BytesIO(data),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/reports/equipments.xlsx")
def equipment_excel_report(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Equipements"
    sheet.append(["Code", "Machine", "Modele", "Fabricant", "Serie", "Fournisseur", "Categorie", "Statut", "Fabrication", "Achat", "Installation", "Garantie"])
    for item in db.query(models.Equipment).order_by(models.Equipment.name):
        sheet.append([
            item.equipment_id, item.name, item.model, item.manufacturer, item.serial_number,
            item.supplier.name if item.supplier else None,
            item.category.name if item.category else None, item.status,
            item.date_manufactured, item.date_purchased, item.date_installed, item.date_warranty_end,
        ])
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    return workbook_response(workbook, "rapport_equipements.xlsx")


@router.get("/reports/maintenance.xlsx")
def maintenance_excel_report(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Maintenance"
    sheet.append(["OT", "Machine", "Titre", "Type", "Priorite", "Statut", "Date planifiee", "Technicien", "Duree estimee", "Duree reelle", "Cloture"])
    for order in db.query(models.WorkOrder).order_by(models.WorkOrder.scheduled_date.desc()):
        sheet.append([
            order.id, order.equipment.name if order.equipment else None, order.title, order.type,
            order.priority, order.status, order.scheduled_date,
            order.assigned_tech.full_name if order.assigned_tech else None,
            order.estimated_duration, order.actual_duration, order.closed_at,
        ])
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    return workbook_response(workbook, "rapport_maintenance.xlsx")


@router.get("/reports/technicians.xlsx")
def technicians_excel_report(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Performance techniciens"
    sheet.append(["Technicien", "Role", "OT assignes", "OT termines", "Heures reelles", "MTTR heures"])
    users = db.query(models.User).outerjoin(models.Role).order_by(models.User.full_name).all()
    for user in users:
        orders = db.query(models.WorkOrder).filter(models.WorkOrder.assigned_tech_id == user.id)
        total = orders.count()
        closed = orders.filter(models.WorkOrder.status == "Terminée").count()
        hours = orders.with_entities(func.sum(models.WorkOrder.actual_duration)).scalar() or 0.0
        corrective = orders.filter(models.WorkOrder.type.in_(["Corrective", "Urgente"])).count() or 1
        sheet.append([user.full_name, user.role.name if user.role else "-", total, closed, hours, round(hours / corrective, 2)])
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    return workbook_response(workbook, "rapport_performance_techniciens.xlsx")


@router.get("/reports/parts-consumption.xlsx")
def parts_consumption_excel_report(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Consommation pieces"
    sheet.append(["Code", "Piece", "Stock actuel", "Stock min", "Stock max", "Valeur stock", "Fournisseur"])
    for part in db.query(models.SparePart).order_by(models.SparePart.code):
        sheet.append([
            part.code, part.name, part.quantity, part.min_stock, part.max_stock,
            round((part.quantity or 0) * (part.price or 0), 2),
            part.supplier.name if part.supplier else "-",
        ])
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    return workbook_response(workbook, "rapport_consommation_pieces.xlsx")


@router.get("/reports/downtime.xlsx")
def downtime_excel_report(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Temps arret machine"
    sheet.append(["Machine", "Code", "Pannes", "Heures reparation", "Dernier statut"])
    equipments = db.query(models.Equipment).order_by(models.Equipment.name).all()
    for equipment in equipments:
        orders = db.query(models.WorkOrder).filter(
            models.WorkOrder.equipment_id == equipment.id,
            models.WorkOrder.type.in_(["Corrective", "Urgente"]),
        )
        sheet.append([
            equipment.name,
            equipment.equipment_id,
            orders.count(),
            round(orders.with_entities(func.sum(models.WorkOrder.actual_duration)).scalar() or 0.0, 2),
            equipment.status,
        ])
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    return workbook_response(workbook, "rapport_temps_arret.xlsx")


@router.get("/reports/maintenance-cost.xlsx")
def maintenance_cost_excel_report(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Couts maintenance"
    sheet.append(["Categorie", "Montant"])
    hours = db.query(func.sum(models.WorkOrder.actual_duration)).scalar() or 0.0
    labor_cost = hours * 45.0
    delivered_po = db.query(func.sum(models.PurchaseOrder.total_amount)).filter(models.PurchaseOrder.status == "Livré").scalar() or 0.0
    stock_value = sum((part.quantity or 0) * (part.price or 0) for part in db.query(models.SparePart).all())
    sheet.append(["Main d'oeuvre", round(labor_cost, 2)])
    sheet.append(["Achats livres", round(delivered_po, 2)])
    sheet.append(["Valeur stock pieces", round(stock_value, 2)])
    sheet.append(["Total maintenance", round(labor_cost + delivered_po, 2)])
    return workbook_response(workbook, "rapport_couts_maintenance.xlsx")


@router.get("/reports/failures.xlsx")
def failures_excel_report(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Analyse pannes"
    sheet.append(["Machine", "OT", "Symptomes / description", "Cause racine", "Action corrective", "Duree", "Technicien"])
    orders = db.query(models.WorkOrder).filter(models.WorkOrder.type.in_(["Corrective", "Urgente"])).order_by(models.WorkOrder.scheduled_date.desc())
    for order in orders:
        comments = "; ".join(item.comment for item in order.checklist_items if item.comment)
        sheet.append([
            order.equipment.name if order.equipment else "-",
            order.id,
            order.description or "-",
            comments or "A qualifier",
            order.title,
            order.actual_duration or 0,
            order.assigned_tech.full_name if order.assigned_tech else "-",
        ])
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    return workbook_response(workbook, "rapport_analyse_pannes.xlsx")


@router.get("/reports/custom.csv")
def custom_csv_report(
    report: str = "maintenance",
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    if report == "parts":
        rows = [["Code", "Piece", "Stock", "Fournisseur"]]
        rows += [[part.code, part.name, part.quantity, part.supplier.name if part.supplier else ""] for part in db.query(models.SparePart).all()]
        return csv_response(rows, "rapport_pieces.csv")
    if report == "equipments":
        rows = [["Code", "Machine", "Statut", "Departement", "Fournisseur"]]
        rows += [[eq.equipment_id, eq.name, eq.status, eq.department.name if eq.department else "", eq.supplier.name if eq.supplier else ""] for eq in db.query(models.Equipment).all()]
        return csv_response(rows, "rapport_equipements.csv")
    rows = [["OT", "Machine", "Type", "Statut", "Technicien", "Date"]]
    rows += [[wo.id, wo.equipment.name if wo.equipment else "", wo.type, wo.status, wo.assigned_tech.full_name if wo.assigned_tech else "", wo.scheduled_date] for wo in db.query(models.WorkOrder).all()]
    return csv_response(rows, "rapport_maintenance.csv")


@router.get("/reports/equipments.pdf")
def equipment_pdf_report(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(admin_or_manager),
):
    output = BytesIO()
    # 24pt margin gives exactly 794pt printable width for landscape A4 (842 x 595)
    document = SimpleDocTemplate(output, pagesize=landscape(A4), rightMargin=24, leftMargin=24, topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet()
    
    # Custom modern paragraph styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=colors.white,
        spaceAfter=4
    )
    date_style = ParagraphStyle(
        'DocDate',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=colors.white,
        alignment=2 # Right-aligned
    )
    
    # 1. Header Banner block (navy background, white text)
    banner_data = [
        [
            Paragraph("<b>EQUIPMENT INVENTORY</b><br/><font size=9 color='#94a3b8'>EMDS World &bull; Official equipment list and real-time status</font>", title_style),
            Paragraph(f"<b>Généré le:</b> {datetime.now().strftime('%d/%m/%Y')}<br/><font size=9 color='#22d3ee'>Total: {db.query(models.Equipment).count()} machines</font>", date_style)
        ]
    ]
    banner_table = Table(banner_data, colWidths=[550, 244])
    banner_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#0f172a')), # Solid dark navy
        ('TEXTCOLOR', (0,0), (-1,-1), colors.white),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 14),
        ('BOTTOMPADDING', (0,0), (-1,-1), 14),
        ('LEFTPADDING', (0,0), (-1,-1), 16),
        ('RIGHTPADDING', (0,0), (-1,-1), 16),
        ('LINEBELOW', (0, 0), (-1, -1), 3, colors.HexColor('#06b6d4')), # 3pt cyan accent bar
    ]))
    
    # 2. Table build
    rows = [["Code", "Machine", "Modèle", "Fournisseur", "Série", "Statut"]]
    for item in db.query(models.Equipment).order_by(models.Equipment.name):
        rows.append([
            item.equipment_id,
            Paragraph(item.name or "", styles["BodyText"]),
            item.model or "-",
            item.supplier.name if item.supplier else "-",
            item.serial_number or "-",
            item.status or "-",
        ])
    
    # Set explicit column widths to span exactly 794pt width
    table = Table(rows, repeatRows=1, colWidths=[90, 220, 120, 130, 134, 100])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("LINEBELOW", (0, 0), (-1, 0), 1.5, colors.HexColor("#14b8a6")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
    ]))
    
    document.build([banner_table, Spacer(1, 16), table])
    output.seek(0)
    return StreamingResponse(output, media_type="application/pdf", headers={"Content-Disposition": 'attachment; filename="rapport_equipements.pdf"'})


@router.get("/reports/work-orders/{work_order_id}.pdf")
def work_order_pdf_report(
    work_order_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    order = db.query(models.WorkOrder).filter(models.WorkOrder.id == work_order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Intervention non trouvee")
    if current_user.role.name == "Technicien" and order.assigned_tech_id != current_user.id:
        raise HTTPException(status_code=403, detail="Rapport non autorise")
    if not order.closed_at:
        raise HTTPException(status_code=409, detail="Le rapport PDF est disponible apres cloture")

    output = BytesIO()
    # 36pt margin gives exactly 523pt printable width for portrait A4 (595 x 842)
    document = SimpleDocTemplate(output, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=32, bottomMargin=32)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitlePortrait',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=20,
        textColor=colors.white,
        spaceAfter=4
    )
    date_style = ParagraphStyle(
        'DocDatePortrait',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=colors.white,
        alignment=2 # Right-aligned
    )
    h2_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#1e293b'),
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True
    )
    label_style = ParagraphStyle(
        "ReportLabel",
        parent=styles["BodyText"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#0f172a"),
    )
    small_style = ParagraphStyle(
        "ReportSmall",
        parent=styles["BodyText"],
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#475569"),
    )
    is_curative = order.type == "Corrective" and bool(order.description and "[DECLARATION MANUELLE]" in order.description)
    report_name = "MAINTENANCE CURATIVE" if is_curative else "RAPPORT D'INTERVENTION"
    clean_description = order.description or "Aucune description."
    if is_curative:
        clean_description = "\n".join(line for line in clean_description.splitlines() if line.strip() and not line.startswith("[DECLARATION MANUELLE]") and not line.startswith("Probleme survenu le:")) or "Aucune description."
    
    # 1. Header Banner block (navy background, white text)
    banner_data = [
        [
            Paragraph(f"<b>{report_name}</b><br/><font size=9 color='#94a3b8'>EMDS World &bull; Work order #{order.id}</font>", title_style),
            Paragraph(f"<b>Date:</b> {datetime.now().strftime('%d/%m/%Y')}<br/><font size=9 color='#22d3ee'>Statut: {order.status}</font>", date_style)
        ]
    ]
    banner_table = Table(banner_data, colWidths=[355, 168])
    banner_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#0f172a')), # Solid dark navy
        ('TEXTCOLOR', (0,0), (-1,-1), colors.white),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 14),
        ('BOTTOMPADDING', (0,0), (-1,-1), 14),
        ('LEFTPADDING', (0,0), (-1,-1), 16),
        ('RIGHTPADDING', (0,0), (-1,-1), 16),
        ('LINEBELOW', (0, 0), (-1, -1), 3, colors.HexColor('#14b8a6')),
    ]))
    
    # 2. Details double-column table
    technician = order.assigned_tech.full_name if order.assigned_tech else "Non assigne"
    details_data = [
        [
            Paragraph("<b>Machine:</b>", styles["BodyText"]),
            Paragraph(f"{order.equipment.name} ({order.equipment.equipment_id})", styles["BodyText"]),
            Paragraph("<b>Heure du problème:</b>" if is_curative else "<b>Date planifiée:</b>", styles["BodyText"]),
            Paragraph(order.scheduled_date.strftime("%d/%m/%Y %H:%M"), styles["BodyText"])
        ],
        [
            Paragraph("<b>Type / Priorité:</b>", styles["BodyText"]),
            Paragraph(f"{'Maintenance curative' if is_curative else order.type} / {order.priority}", styles["BodyText"]),
            Paragraph("<b>Date de clôture:</b>", styles["BodyText"]),
            Paragraph(order.closed_at.strftime("%d/%m/%Y %H:%M") if order.closed_at else "-", styles["BodyText"])
        ],
        [
            Paragraph("<b>Technicien:</b>", styles["BodyText"]),
            Paragraph(technician, styles["BodyText"]),
            Paragraph("<b>Durée réelle:</b>", styles["BodyText"]),
            Paragraph(f"{order.actual_duration or 0:g} h", styles["BodyText"])
        ]
    ]
    info_table = Table(details_data, colWidths=[90, 171, 90, 172])
    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f8fafc")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f8fafc")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))

    curative_table = None
    if is_curative:
        curative_table = Table([[
            Paragraph("<b>DECLARATION MANUELLE</b><br/><font size=9 color='#7f1d1d'>Incident signalé depuis la fiche machine.</font>", styles["BodyText"]),
            Paragraph(f"<b>Problème survenu le</b><br/>{order.scheduled_date.strftime('%d/%m/%Y à %H:%M')}", small_style),
        ]], colWidths=[340, 183])
        curative_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff7ed")),
            ("BOX", (0, 0), (-1, -1), .7, colors.HexColor("#fb923c")),
            ("LINELEFT", (0, 0), (0, 0), 4, colors.HexColor("#ef4444")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ]))
    
    # 3. Checklist table
    checklist = [["État", "Point de contrôle", "Valeur / constat"]]
    closing_comment = ""
    technician_signature = None
    for item in order.checklist_items:
        if item.type == "signature":
            technician_signature = item.signature_data or technician_signature
            closing_comment = item.comment or closing_comment
            continue
        value = item.pass_fail or (f"{item.numeric_value:g} {item.numeric_unit or ''}" if item.numeric_value is not None else item.comment or "-")
        checklist.append(["OK" if item.checked else "Non", Paragraph(item.description, styles["BodyText"]), Paragraph(value, styles["BodyText"])])
            
    checklist_table = Table(checklist, repeatRows=1, colWidths=[45, 318, 160])
    checklist_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("LINEBELOW", (0, 0), (-1, 0), 1.5, colors.HexColor("#06b6d4")), # Cyan header highlight
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
    ]))
    
    # 4. Technician Observations callout box
    obs_data = [[
        Paragraph(closing_comment or "Aucune constatation consignée.", styles["BodyText"])
    ]]
    obs_table = Table(obs_data, colWidths=[523])
    obs_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ("LINELEFT", (0, 0), (0, -1), 3, colors.HexColor("#14b8a6")),
        ("PADDING", (0, 0), (-1, -1), 10),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
    ]))
    
    # 4.5 Photos (machine reference photo + technician-attached intervention photos)
    photo_entries = []
    if order.equipment:
        machine_photo_url = order.equipment.photo_main
        if not machine_photo_url and order.equipment.photos:
            main_photo = next((photo for photo in order.equipment.photos if photo.is_main), order.equipment.photos[0])
            machine_photo_url = main_photo.file_url
        equipment_photo = _stored_image(machine_photo_url, width=150, height=150)
        if equipment_photo:
            photo_entries.append((equipment_photo, f"Machine : {order.equipment.name}"))
    for photo in order.photos:
        photo_image = _stored_image(photo.file_url, width=150, height=150)
        if photo_image:
            photo_entries.append((photo_image, photo.description or "Photo d'intervention"))

    photos_table = None
    if photo_entries:
        photo_caption_style = ParagraphStyle(
            "PhotoCaption", parent=small_style, alignment=1, spaceBefore=4,
        )
        columns = 3
        photo_col_width = 523 / columns
        photo_rows = []
        for i in range(0, len(photo_entries), columns):
            chunk = photo_entries[i:i + columns]
            row = [[image, Paragraph(escape(caption), photo_caption_style)] for image, caption in chunk]
            row += [""] * (columns - len(row))
            photo_rows.append(row)
        photos_table = Table(photo_rows, colWidths=[photo_col_width] * columns)
        photos_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))

    # 5. Signature Block (Visa boxes)
    signed_at = order.closed_at.strftime("%d/%m/%Y %H:%M") if order.closed_at else "-"
    sig_data = [
        [
            [
                Paragraph("Visa du Technicien", label_style),
                Spacer(1, 8),
                _signature_image(technician_signature, width=210, height=70),
                Spacer(1, 8),
                Paragraph(f"Signe par: {technician}", small_style),
                Paragraph(f"Date: {signed_at}", small_style),
            ],
            [
                Paragraph("Visa du Responsable Maintenance", label_style),
                Spacer(1, 26),
                Paragraph("________________________________", styles["BodyText"]),
                Spacer(1, 6),
                Paragraph("Signature & Date", small_style),
            ]
        ]
    ]
    sig_table = Table(sig_data, colWidths=[250, 273])
    sig_table.setStyle(TableStyle([
        ("BOX", (0, 0), (0, 0), 0.5, colors.HexColor("#cbd5e1")),
        ("BOX", (1, 0), (1, 0), 0.5, colors.HexColor("#cbd5e1")),
        ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#ecfeff")),
        ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#f8fafc")),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEABOVE", (0, 0), (0, 0), 2, colors.HexColor("#14b8a6")),
        ("LINEABOVE", (1, 0), (1, 0), 2, colors.HexColor("#94a3b8")),
    ]))
    
    story = [
        banner_table,
        Spacer(1, 16),
        info_table,
        Spacer(1, 12),
        Paragraph("Description des travaux", h2_style),
        Paragraph(escape(clean_description).replace("\n", "<br/>"), styles["BodyText"]),
        Spacer(1, 12),
        Paragraph("Points de contrôle validés", h2_style),
        checklist_table,
        Spacer(1, 12),
        Paragraph("Observations de clôture", h2_style),
        obs_table,
    ]
    if photos_table:
        story.extend([Spacer(1, 12), Paragraph("Photos", h2_style), photos_table])
    story.extend([Spacer(1, 20), sig_table])
    if curative_table:
        story[3:3] = [Spacer(1, 10), curative_table]
    
    document.build(story)
    output.seek(0)
    filename = f"rapport_intervention_{order.id}.pdf"
    return StreamingResponse(output, media_type="application/pdf", headers={
        "Content-Disposition": f'attachment; filename=\"{filename}\"',
        "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
        "Pragma": "no-cache",
    })
