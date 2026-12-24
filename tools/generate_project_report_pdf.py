"""Generate the branded EMDS World development report PDF."""

from __future__ import annotations

import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Image,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "reports" / "project_development_report.md"
OUTPUT = ROOT / "docs" / "reports" / "EMDS_World_Project_Development_Report.pdf"
LOGO = ROOT / "frontend" / "src" / "assets" / "branding" / "emds-world-logo.png"

NAVY = colors.HexColor("#151B6B")
GREEN = colors.HexColor("#238B2A")
YELLOW = colors.HexColor("#F5E600")
INK = colors.HexColor("#172033")
MUTED = colors.HexColor("#5B6475")
LIGHT = colors.HexColor("#F2F5F8")
RULE = colors.HexColor("#D8DEE8")


def inline_markup(text: str) -> str:
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"`([^`]+)`", r"<font name='Courier'>\1</font>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", text)
    return text


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(RULE)
    canvas.line(18 * mm, 15 * mm, A4[0] - 18 * mm, 15 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 10 * mm, "EMDS World — Project Development Report")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_styles():
    base = getSampleStyleSheet()
    return {
        "body": ParagraphStyle(
            "Body", parent=base["BodyText"], fontName="Helvetica", fontSize=9.5,
            leading=14, textColor=INK, spaceAfter=6,
        ),
        "h1": ParagraphStyle(
            "H1", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=20,
            leading=24, textColor=NAVY, spaceBefore=14, spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "H2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=14,
            leading=18, textColor=GREEN, spaceBefore=12, spaceAfter=6,
        ),
        "h3": ParagraphStyle(
            "H3", parent=base["Heading3"], fontName="Helvetica-Bold", fontSize=11,
            leading=14, textColor=NAVY, spaceBefore=8, spaceAfter=4,
        ),
        "title": ParagraphStyle(
            "Title", parent=base["Title"], fontName="Helvetica-Bold", fontSize=26,
            leading=31, textColor=NAVY, alignment=TA_CENTER, spaceAfter=8,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle", parent=base["BodyText"], fontName="Helvetica", fontSize=12,
            leading=18, textColor=MUTED, alignment=TA_CENTER,
        ),
        "meta": ParagraphStyle(
            "Meta", parent=base["BodyText"], fontName="Helvetica", fontSize=9,
            leading=14, textColor=MUTED, alignment=TA_CENTER,
        ),
        "code": ParagraphStyle(
            "Code", parent=base["Code"], fontName="Courier", fontSize=7.5,
            leading=10, textColor=INK, backColor=LIGHT, borderPadding=8,
            borderColor=RULE, borderWidth=.5, spaceBefore=5, spaceAfter=8,
        ),
        "table": ParagraphStyle(
            "Table", parent=base["BodyText"], fontName="Helvetica", fontSize=7.5,
            leading=10, textColor=INK,
        ),
    }


def parse_markdown(lines: list[str], styles) -> list:
    story = []
    paragraph: list[str] = []
    bullets: list[str] = []
    numbers: list[str] = []
    in_code = False
    code_lines: list[str] = []

    def flush_paragraph():
        if paragraph:
            story.append(Paragraph(inline_markup(" ".join(paragraph)), styles["body"]))
            paragraph.clear()

    def flush_lists():
        if bullets:
            items = [ListItem(Paragraph(inline_markup(x), styles["body"]), leftIndent=5) for x in bullets]
            story.append(ListFlowable(items, bulletType="bullet", leftIndent=16, bulletColor=GREEN, spaceAfter=6))
            bullets.clear()
        if numbers:
            items = [ListItem(Paragraph(inline_markup(x), styles["body"]), leftIndent=5) for x in numbers]
            story.append(ListFlowable(items, bulletType="1", start="1", leftIndent=20, bulletColor=NAVY, spaceAfter=6))
            numbers.clear()

    i = 0
    while i < len(lines):
        raw = lines[i].rstrip("\n")
        line = raw.strip()
        if line.startswith("```"):
            flush_paragraph(); flush_lists()
            if in_code:
                story.append(Paragraph("<br/>".join(inline_markup(x) for x in code_lines), styles["code"]))
                code_lines.clear()
            in_code = not in_code
            i += 1
            continue
        if in_code:
            code_lines.append(raw)
            i += 1
            continue
        if not line:
            flush_paragraph(); flush_lists(); i += 1; continue
        if line == "---":
            flush_paragraph(); flush_lists()
            story.append(Spacer(1, 3)); story.append(HRFlowable(width="100%", thickness=.7, color=RULE)); story.append(Spacer(1, 5))
            i += 1; continue
        if line.startswith("# "):
            i += 1
            continue
        if line.startswith("### "):
            flush_paragraph(); flush_lists()
            story.append(Paragraph(inline_markup(line[4:]), styles["h3"])); i += 1; continue
        if line.startswith("## "):
            flush_paragraph(); flush_lists()
            story.append(Paragraph(inline_markup(line[3:]), styles["h1"])); i += 1; continue
        if line.startswith("| ") and i + 1 < len(lines) and re.match(r"^\|[-: |]+\|$", lines[i + 1].strip()):
            flush_paragraph(); flush_lists()
            rows = []
            header = [cell.strip() for cell in line.strip("|").split("|")]
            rows.append([Paragraph(f"<b>{inline_markup(cell)}</b>", styles["table"]) for cell in header])
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [cell.strip() for cell in lines[i].strip().strip("|").split("|")]
                rows.append([Paragraph(inline_markup(cell), styles["table"]) for cell in cells])
                i += 1
            width = 174 * mm
            first = 36 * mm if len(header) == 3 else width / len(header)
            col_widths = [first] + [(width - first) / (len(header) - 1)] * (len(header) - 1)
            table = Table(rows, colWidths=col_widths, repeatRows=1, hAlign="LEFT")
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("BACKGROUND", (0, 1), (-1, -1), colors.white), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
                ("GRID", (0, 0), (-1, -1), .35, RULE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.append(table); story.append(Spacer(1, 8)); continue
        bullet_match = re.match(r"^-\s+(.+)$", line)
        number_match = re.match(r"^\d+\.\s+(.+)$", line)
        if bullet_match:
            flush_paragraph()
            if numbers: flush_lists()
            bullets.append(bullet_match.group(1)); i += 1; continue
        if number_match:
            flush_paragraph()
            if bullets: flush_lists()
            numbers.append(number_match.group(1)); i += 1; continue
        paragraph.append(line)
        i += 1

    flush_paragraph(); flush_lists()
    return story


def main():
    styles = build_styles()
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    document = SimpleDocTemplate(
        str(OUTPUT), pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm,
        topMargin=18 * mm, bottomMargin=22 * mm,
        title="EMDS World Project Development Report", author="EMDS World",
        subject="Project history, architecture, completed work, and roadmap",
    )
    story = []
    if LOGO.exists():
        logo = Image(str(LOGO), width=112 * mm, height=74.7 * mm)
        logo.hAlign = "CENTER"
        story.extend([Spacer(1, 22 * mm), logo, Spacer(1, 10 * mm)])
    story.extend([
        Paragraph("EMDS World", styles["title"]),
        Paragraph("Project Development Report", styles["subtitle"]),
        Spacer(1, 6 * mm),
        HRFlowable(width="55%", thickness=2, color=YELLOW, hAlign="CENTER"),
        Spacer(1, 7 * mm),
        Paragraph("Computerized Maintenance Management System (CMMS)", styles["meta"]),
        Paragraph("Development history, objectives, architecture, delivered capabilities, validation, and roadmap", styles["meta"]),
        Spacer(1, 22 * mm),
        Paragraph("July 2026", styles["meta"]),
        PageBreak(),
    ])
    story.extend(parse_markdown(lines, styles))
    document.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
