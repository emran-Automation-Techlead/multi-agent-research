import io
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.enums import TA_CENTER

from models import ResearchReport


def generate_markdown_export(report: ResearchReport) -> str:
    lines = [
        f"# {report.title}",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}  "
        f"|  **Sources:** {report.total_sources}  "
        f"|  **Quality Score:** {report.quality_score:.0%}",
        "",
        "---",
        "",
        report.full_text,
    ]
    return "\n".join(lines)


def generate_pdf_export(report: ResearchReport) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                             leftMargin=2*cm, rightMargin=2*cm,
                             topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    story = []

    title_style = ParagraphStyle("Title", parent=styles["Heading1"],
                                  fontSize=20, textColor=colors.HexColor("#1e40af"),
                                  alignment=TA_CENTER, spaceAfter=8)
    meta_style = ParagraphStyle("Meta", parent=styles["Normal"],
                                 fontSize=10, textColor=colors.HexColor("#6b7280"),
                                 alignment=TA_CENTER, spaceAfter=16)

    story.append(Paragraph(report.title, title_style))
    story.append(Paragraph(
        f"Generated {datetime.now().strftime('%d %b %Y')} · "
        f"{report.total_sources} sources · Quality {report.quality_score:.0%}",
        meta_style
    ))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#e5e7eb")))
    story.append(Spacer(1, 0.4*cm))

    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13,
                         textColor=colors.HexColor("#1e40af"), spaceBefore=14, spaceAfter=6)
    body = styles["BodyText"]

    # Render full text sections
    for line in report.full_text.split("\n"):
        line = line.strip()
        if not line:
            story.append(Spacer(1, 0.2*cm))
        elif line.startswith("## "):
            story.append(Paragraph(line[3:], h2))
        elif line.startswith("### "):
            story.append(Paragraph(line[4:], styles["Heading3"]))
        else:
            story.append(Paragraph(line, body))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()
