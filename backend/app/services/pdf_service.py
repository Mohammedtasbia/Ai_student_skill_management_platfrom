"""ReportLab PDF generation service for downloadable student and analytics reports."""

from __future__ import annotations

from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.app.models.entities import Report, User


def build_report_pdf(report: Report, user: User) -> bytes:
    """Render a structured, branded PDF document from a persisted Report record."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title=report.title,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SkillSyncTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#11265c"),
        spaceAfter=6,
    )
    sub_style = ParagraphStyle(
        "SkillSyncSub",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=14,
    )
    h2_style = ParagraphStyle(
        "SkillSyncH2",
        parent=styles["Heading2"],
        fontSize=13,
        textColor=colors.HexColor("#1d4ed8"),
        spaceBefore=10,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "SkillSyncBody",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=4,
    )

    story = [
        Paragraph("AI Student Skill Management Platform", title_style),
        Paragraph(
            escape(
                f"{report.title} | Student: {user.full_name} ({user.email}) | "
                f"Generated: {report.created_at.strftime('%Y-%m-%d %H:%M UTC')}"
            ),
            sub_style,
        ),
    ]

    if report.metrics:
        rows = [["Metric", "Value"]]
        for k, v in report.metrics.items():
            label = str(k).replace("_", " ").title()
            rows.append([label, str(v if v is not None else "N/A")])
        table = Table(rows, colWidths=[2.6 * inch, 4.2 * inch])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1d4ed8")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f8fafc")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(table)
        story.append(Spacer(1, 14))

    for raw_line in report.content_markdown.splitlines():
        line = raw_line.strip()
        if not line:
            story.append(Spacer(1, 6))
            continue
        if line.startswith("# "):
            continue
        if line.startswith("## "):
            story.append(Paragraph(escape(line[3:].strip()), h2_style))
        else:
            clean = escape(line.replace("**", ""))
            story.append(Paragraph(clean, body_style))

    doc.build(story)
    return buffer.getvalue()
