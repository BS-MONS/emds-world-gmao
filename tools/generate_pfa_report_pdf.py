"""Generate the academic PFA-style EMDS World report."""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from generate_project_report_pdf import GREEN, INK, LIGHT, MUTED, NAVY, RULE, build_styles, footer, parse_markdown


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "reports" / "rapport_pfa_emds_world.md"
OUTPUT = ROOT / "docs" / "reports" / "Rapport_PFA_EMDS_World.pdf"
LOGO = ROOT / "frontend" / "src" / "assets" / "branding" / "emds-world-logo.png"


def centered(text, style, space=5):
    return [Paragraph(text, style), Spacer(1, space * mm)]


def academic_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Times-Roman", 8)
    canvas.setFillColor(MUTED)
    canvas.drawCentredString(A4[0] / 2, 10 * mm, str(doc.page))
    canvas.setStrokeColor(RULE)
    canvas.line(22 * mm, 15 * mm, A4[0] - 22 * mm, 15 * mm)
    canvas.restoreState()


def main():
    styles = build_styles()
    styles["body"] = ParagraphStyle("AcademicBody", parent=styles["body"], fontName="Times-Roman", fontSize=10.5, leading=16, alignment=TA_JUSTIFY, firstLineIndent=7 * mm, spaceAfter=6)
    styles["h1"] = ParagraphStyle("AcademicH1", parent=styles["h1"], fontName="Times-Bold", fontSize=18, leading=22, textColor=INK, alignment=TA_CENTER, spaceBefore=8, spaceAfter=12)
    styles["h3"] = ParagraphStyle("AcademicH3", parent=styles["h3"], fontName="Times-Bold", fontSize=12, leading=15, textColor=INK)
    cover_big = ParagraphStyle("CoverBig", fontName="Helvetica-Bold", fontSize=21, leading=26, alignment=TA_CENTER, textColor=NAVY)
    cover = ParagraphStyle("Cover", fontName="Helvetica", fontSize=11, leading=16, alignment=TA_CENTER, textColor=INK)
    prelim_title = ParagraphStyle("PrelimTitle", fontName="Times-Bold", fontSize=19, leading=24, alignment=TA_CENTER, textColor=INK, spaceAfter=15)
    prelim = ParagraphStyle("Prelim", fontName="Times-Roman", fontSize=11, leading=18, alignment=TA_JUSTIFY, firstLineIndent=8 * mm)
    toc = ParagraphStyle("TOC", fontName="Times-Roman", fontSize=10, leading=15, textColor=INK)

    doc = SimpleDocTemplate(str(OUTPUT), pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm, topMargin=20 * mm, bottomMargin=22 * mm,
                            title="Rapport PFA — EMDS World", author="[Nom(s) de l’étudiant / des étudiants]", subject="Conception et réalisation d’une plateforme GMAO")
    story = []

    # Institutional cover inspired by the supplied reference, with editable identity fields.
    story += centered("1ère Année Cycle d’Ingénieur", cover, 2)
    story += centered("École Marocaine des Sciences de l’Ingénieur de Tanger", cover, 8)
    story.append(Image(str(LOGO), width=90 * mm, height=60 * mm)); story[-1].hAlign = "CENTER"
    story.append(Spacer(1, 7 * mm))
    story += centered("PROJET DE FIN D’ANNÉE", cover_big, 7)
    story += centered("Filière", cover, 1)
    story += centered("Ingénierie Informatique et Réseaux", ParagraphStyle("coverbold", parent=cover, fontName="Helvetica-Bold"), 6)
    story += centered("Intitulé du Projet", cover, 2)
    story += centered("EMDS WORLD", cover_big, 1)
    story += centered("Plateforme intelligente de Gestion de Maintenance Assistée par Ordinateur", ParagraphStyle("covertitle", parent=cover, fontName="Helvetica-Bold", fontSize=13, leading=18), 8)
    info = [["Réalisé par :", "[Nom(s) et prénom(s)]"], ["Encadrant pédagogique :", "[Nom de l’encadrant(e)]"], ["Membres du jury :", "[Noms des membres du jury]"]]
    table = Table(info, colWidths=[55 * mm, 100 * mm])
    table.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 10), ("FONT", (0, 0), (0, -1), "Helvetica-Bold", 10), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    story += [table, Spacer(1, 8 * mm)]
    story += centered("Année Universitaire 2025–2026", ParagraphStyle("year", parent=cover, fontName="Helvetica-Bold"), 0)
    story.append(PageBreak())

    story += [Paragraph("Résumé", prelim_title), Paragraph("Dans un contexte industriel où la disponibilité des équipements conditionne directement la productivité, les méthodes de suivi dispersées limitent la planification, la traçabilité et l’analyse. Ce projet présente EMDS World, une plateforme full-stack de Gestion de Maintenance Assistée par Ordinateur couvrant les équipements, les ordres de travail, les checklists terrain, les stocks, les fournisseurs, l’IoT, les notifications et les rapports. La solution associe une API FastAPI sécurisée par JWT et RBAC, une couche SQLAlchemy compatible SQLite/PostgreSQL, un frontend React 19, une application mobile Expo et une synchronisation Supabase optionnelle. L’approche local-first garantit la continuité sans Internet, tandis que Docker, les health checks et GitHub Actions préparent l’exploitation. Les validations confirment un build web optimisé, une configuration mobile valide, une API saine et des packages Windows fonctionnels.", prelim), Spacer(1, 6 * mm), Paragraph("<b>Mots-clés :</b> GMAO, CMMS, maintenance industrielle, FastAPI, React, React Native, SQLite, PostgreSQL, IoT, RBAC.", prelim), PageBreak()]
    story += [Paragraph("Abstract", prelim_title), Paragraph("Industrial equipment availability directly affects productivity, safety, and operational cost. This report presents EMDS World, a full-stack Computerized Maintenance Management System covering assets, work orders, field checklists, inventory, suppliers, IoT telemetry, alerts, and reporting. The platform combines a FastAPI REST API secured with JWT and role-based access control, a SQLAlchemy data layer supporting SQLite and PostgreSQL, a React 19 web client, an Expo mobile client, and optional Supabase replication. Its local-first design supports disconnected environments, while Docker health checks and continuous integration improve production readiness. Validation confirms successful web lint/build, backend health tests, mobile configuration, container configuration, and Windows packaging.", prelim), Spacer(1, 6 * mm), Paragraph("<b>Keywords:</b> CMMS, industrial maintenance, FastAPI, React, React Native, SQLite, PostgreSQL, IoT, RBAC.", prelim), PageBreak()]
    story += [Paragraph("Dédicace", prelim_title), Paragraph("Je dédie ce travail à ma famille et à toutes les personnes qui m’ont accompagné tout au long de mon parcours. Leur confiance, leurs sacrifices, leurs encouragements et leur soutien ont constitué une source permanente de motivation. Que ce projet soit le témoignage de ma reconnaissance et de ma volonté de mettre les connaissances acquises au service de solutions utiles au monde industriel.", prelim), PageBreak()]
    story += [Paragraph("Remerciements", prelim_title), Paragraph("Je tiens à exprimer ma profonde gratitude à mon encadrant(e) pédagogique pour sa disponibilité, ses orientations et la rigueur de son accompagnement. Je remercie également le corps enseignant et administratif de l’École Marocaine des Sciences de l’Ingénieur pour les connaissances transmises et les conditions offertes à la réalisation de ce projet. Mes remerciements s’adressent enfin à toutes les personnes ayant contribué aux échanges fonctionnels, aux tests et à l’amélioration d’EMDS World.", prelim), PageBreak()]

    story.append(Paragraph("Liste des abréviations", prelim_title))
    abbreviations = [["API", "Application Programming Interface"], ["CMMS", "Computerized Maintenance Management System"], ["GMAO", "Gestion de Maintenance Assistée par Ordinateur"], ["IoT", "Internet of Things"], ["JWT", "JSON Web Token"], ["MTBF", "Mean Time Between Failures"], ["MTTR", "Mean Time To Repair"], ["OEE / TRS", "Overall Equipment Effectiveness / Taux de Rendement Synthétique"], ["ORM", "Object Relational Mapping"], ["PWA", "Progressive Web Application"], ["RBAC", "Role-Based Access Control"], ["REST", "Representational State Transfer"], ["TOTP", "Time-based One-Time Password"], ["UI / UX", "User Interface / User Experience"]]
    ab = Table(abbreviations, colWidths=[35 * mm, 120 * mm])
    ab.setStyle(TableStyle([("FONT", (0, 0), (0, -1), "Helvetica-Bold", 9), ("FONT", (1, 0), (1, -1), "Helvetica", 9), ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, LIGHT]), ("GRID", (0, 0), (-1, -1), .3, RULE), ("PADDING", (0, 0), (-1, -1), 5)]))
    story += [ab, PageBreak()]

    story.append(Paragraph("Table des matières", prelim_title))
    toc_rows = [
        ("Introduction générale", "1"), ("Chapitre 1 — Contexte et problématique", "3"), ("1.1 Contexte de la maintenance industrielle", "3"), ("1.2 Problématique", "4"), ("1.3 Objectifs et acteurs", "5"),
        ("Chapitre 2 — État de l’art", "8"), ("2.1 Concepts fondamentaux", "8"), ("2.2 Solutions existantes", "9"), ("2.3 Technologies et positionnement", "11"),
        ("Chapitre 3 — Conception et architecture", "13"), ("3.1 Architecture générale", "13"), ("3.2 Modèle de données", "15"), ("3.3 Cas d’utilisation et sécurité", "17"), ("3.4 Choix technologiques", "19"),
        ("Chapitre 4 — Développement, validation et résultats", "22"), ("4.1 Fonctionnalités réalisées", "23"), ("4.2 Optimisation et sécurité", "27"), ("4.3 Validation, difficultés et limites", "29"),
        ("Conclusion générale et perspectives", "32"), ("Bibliographie", "34")]
    for label, page in toc_rows:
        story.append(Table([[Paragraph(label, toc), Paragraph(". " * 25, toc), Paragraph(page, toc)]], colWidths=[115 * mm, 30 * mm, 10 * mm], style=TableStyle([("VALIGN", (0, 0), (-1, -1), "BOTTOM")])) )
    story.append(PageBreak())

    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    # Split major sections so each academic chapter begins on a new page.
    section = []
    first = True
    for line in lines[1:]:
        if line.startswith("## ") and section:
            story.extend(parse_markdown(section, styles)); section = []
            story.append(PageBreak())
        section.append(line)
    if section:
        story.extend(parse_markdown(section, styles))

    doc.build(story, onFirstPage=academic_footer, onLaterPages=academic_footer)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
