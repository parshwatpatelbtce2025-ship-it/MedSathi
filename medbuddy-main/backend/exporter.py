"""
exporter.py
===========
Generates a clean, professional PDF report from MedBuddy's JSON output.
Uses ReportLab Platypus for structured layout.

Install:
    pip install reportlab
"""

from io import BytesIO
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, KeepTogether
)


# ── Colour Palette ────────────────────────────────────────────────────────────
DARK_BLUE   = colors.HexColor("#0f172a")
MED_BLUE    = colors.HexColor("#1e3a5f")
ACCENT_CYAN = colors.HexColor("#06b6d4")
ALERT_RED   = colors.HexColor("#dc2626")
ALERT_BG    = colors.HexColor("#fef2f2")
WARNING_BG  = colors.HexColor("#fffbeb")
WARNING_AMB = colors.HexColor("#d97706")
SUCCESS_BG  = colors.HexColor("#f0fdf4")
SUCCESS_GRN = colors.HexColor("#16a34a")
LIGHT_GREY  = colors.HexColor("#f8fafc")
MID_GREY    = colors.HexColor("#94a3b8")
TEXT_DARK   = colors.HexColor("#1e293b")
TEXT_MID    = colors.HexColor("#475569")
WHITE       = colors.white


# ── Styles ────────────────────────────────────────────────────────────────────
def build_styles():
    base = getSampleStyleSheet()

    styles = {
        "title": ParagraphStyle(
            "title",
            fontSize=26, fontName="Helvetica-Bold",
            textColor=WHITE, alignment=TA_CENTER, spaceAfter=4
        ),
        "subtitle": ParagraphStyle(
            "subtitle",
            fontSize=11, fontName="Helvetica",
            textColor=colors.HexColor("#a5f3fc"), alignment=TA_CENTER, spaceAfter=2
        ),
        "section_heading": ParagraphStyle(
            "section_heading",
            fontSize=13, fontName="Helvetica-Bold",
            textColor=DARK_BLUE, spaceBefore=14, spaceAfter=6,
            borderPad=4
        ),
        "label": ParagraphStyle(
            "label",
            fontSize=8, fontName="Helvetica-Bold",
            textColor=MID_GREY, spaceAfter=2,
            leading=10
        ),
        "body": ParagraphStyle(
            "body",
            fontSize=10, fontName="Helvetica",
            textColor=TEXT_DARK, spaceAfter=4, leading=15
        ),
        "body_small": ParagraphStyle(
            "body_small",
            fontSize=9, fontName="Helvetica",
            textColor=TEXT_MID, spaceAfter=3, leading=13
        ),
        "family_summary": ParagraphStyle(
            "family_summary",
            fontSize=12, fontName="Helvetica-BoldOblique",
            textColor=MED_BLUE, spaceAfter=4, leading=18,
            alignment=TA_CENTER
        ),
        "alert_medicine": ParagraphStyle(
            "alert_medicine",
            fontSize=10, fontName="Helvetica-Bold",
            textColor=ALERT_RED, spaceAfter=3
        ),
        "alert_body": ParagraphStyle(
            "alert_body",
            fontSize=9, fontName="Helvetica",
            textColor=TEXT_DARK, spaceAfter=2, leading=13
        ),
        "checklist_item": ParagraphStyle(
            "checklist_item",
            fontSize=10, fontName="Helvetica",
            textColor=TEXT_DARK, spaceAfter=3, leading=14,
            leftIndent=8
        ),
        "disclaimer": ParagraphStyle(
            "disclaimer",
            fontSize=8, fontName="Helvetica-Oblique",
            textColor=MID_GREY, alignment=TA_CENTER, leading=12
        ),
    }
    return styles


# ── Helper: Safe text ─────────────────────────────────────────────────────────
def safe(text: str) -> str:
    """Escapes special XML chars for ReportLab Paragraph."""
    if not text or text == "Not mentioned in document":
        return "—"
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ── Section: Header ───────────────────────────────────────────────────────────
def build_header(styles, data: dict) -> list:
    elements = []

    # Header background table
    date_str = datetime.now().strftime("%d %B %Y")
    header_data = [
        [Paragraph("MedBuddy", styles["title"])],
        [Paragraph("AI-Powered Medical Document Summary", styles["subtitle"])],
        [Paragraph(f"Generated on {date_str}", styles["subtitle"])],
    ]
    header_table = Table(header_data, colWidths=[170*mm])
    header_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), DARK_BLUE),
        ("TOPPADDING",    (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("ROUNDEDCORNERS", [6]),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 10))

    # Family summary banner
    summary = data.get("family_summary", "")
    if summary and "Not mentioned" not in summary:
        summary_data = [[Paragraph(f'"{safe(summary)}"', styles["family_summary"])]]
        summary_table = Table(summary_data, colWidths=[170*mm])
        summary_table.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), colors.HexColor("#e0f2fe")),
            ("TOPPADDING",    (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ("LEFTPADDING",   (0, 0), (-1, -1), 14),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 14),
            ("ROUNDEDCORNERS", [4]),
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 8))

    return elements


# ── Section: Diagnosis ────────────────────────────────────────────────────────
def build_diagnosis(styles, data: dict) -> list:
    elements = []
    elements.append(Paragraph("📋  Diagnosis", styles["section_heading"]))
    elements.append(HRFlowable(width="100%", thickness=1, color=ACCENT_CYAN, spaceAfter=6))

    diag_data = [
        [
            Paragraph("WHAT THE DOCTOR WROTE", styles["label"]),
            Paragraph("WHAT IT MEANS", styles["label"]),
        ],
        [
            Paragraph(safe(data.get("original_diagnosis", "")), styles["body"]),
            Paragraph(safe(data.get("diagnosis", "")), styles["body"]),
        ]
    ]
    diag_table = Table(diag_data, colWidths=[82*mm, 88*mm])
    diag_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 1), (0, 1), LIGHT_GREY),
        ("BACKGROUND",    (1, 1), (1, 1), colors.HexColor("#e0f2fe")),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("GRID",          (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("ROUNDEDCORNERS", [4]),
    ]))
    elements.append(diag_table)
    elements.append(Spacer(1, 10))
    return elements


# ── Section: Medications ──────────────────────────────────────────────────────
def build_medications(styles, data: dict) -> list:
    elements = []
    medications = data.get("medications", [])
    if not medications:
        return elements

    elements.append(Paragraph("💊  Medication Schedule", styles["section_heading"]))
    elements.append(HRFlowable(width="100%", thickness=1, color=ACCENT_CYAN, spaceAfter=6))

    # Table header
    med_data = [[
        Paragraph("MEDICINE", styles["label"]),
        Paragraph("DOSE", styles["label"]),
        Paragraph("WHEN TO TAKE", styles["label"]),
        Paragraph("HOW LONG", styles["label"]),
    ]]

    for med in medications:
        med_data.append([
            Paragraph(safe(med.get("name", "")), styles["body"]),
            Paragraph(safe(med.get("dosage", "")), styles["body"]),
            Paragraph(safe(med.get("timing", "")), styles["body_small"]),
            Paragraph(safe(med.get("duration", "")), styles["body"]),
        ])

    col_widths = [55*mm, 28*mm, 57*mm, 30*mm]
    med_table = Table(med_data, colWidths=col_widths, repeatRows=1)
    med_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0), DARK_BLUE),
        ("TEXTCOLOR",     (0, 0), (-1, 0), WHITE),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [WHITE, LIGHT_GREY]),
        ("TOPPADDING",    (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 8),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("GRID",          (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
    ]))
    elements.append(med_table)
    elements.append(Spacer(1, 10))
    return elements


# ── Section: Side Effects ─────────────────────────────────────────────────────
def build_side_effects(styles, data: dict) -> list:
    elements = []
    side_effects = data.get("side_effects", [])
    if not side_effects:
        return elements

    elements.append(Paragraph("⚠️  Side Effect Alerts", styles["section_heading"]))
    elements.append(HRFlowable(width="100%", thickness=1, color=ACCENT_CYAN, spaceAfter=6))

    for se in side_effects:
        medicine = safe(se.get("medicine", ""))
        watch_for = se.get("watch_for", [])
        call_if = safe(se.get("call_doctor_if", ""))

        watch_text = ", ".join(watch_for) if watch_for else "—"

        card_data = [
            [Paragraph(medicine, styles["alert_medicine"])],
            [Paragraph(f"<b>Watch for:</b> {safe(watch_text)}", styles["alert_body"])],
            [Paragraph(f"🚨 <b>Call doctor if:</b> {call_if}", styles["alert_body"])],
        ]
        card = Table(card_data, colWidths=[170*mm])
        card.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), ALERT_BG),
            ("LEFTPADDING",   (0, 0), (-1, -1), 12),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
            ("TOPPADDING",    (0, 0), (0, 0), 8),
            ("BOTTOMPADDING", (0, -1), (-1, -1), 8),
            ("TOPPADDING",    (0, 1), (-1, -1), 2),
            ("LINEBEFORE",    (0, 0), (0, -1), 3, ALERT_RED),
            ("ROUNDEDCORNERS", [4]),
        ]))
        elements.append(KeepTogether([card, Spacer(1, 5)]))

    elements.append(Spacer(1, 5))
    return elements


# ── Section: Follow-up Checklist ──────────────────────────────────────────────
def build_checklist(styles, data: dict) -> list:
    elements = []
    checklist = data.get("followup_checklist", [])
    if not checklist:
        return elements

    elements.append(Paragraph("✅  Follow-up Checklist", styles["section_heading"]))
    elements.append(HRFlowable(width="100%", thickness=1, color=ACCENT_CYAN, spaceAfter=6))

    for item in checklist:
        text = safe(item.get("item", ""))
        check_data = [[
            Paragraph("☐", styles["body"]),
            Paragraph(text, styles["checklist_item"]),
        ]]
        check_table = Table(check_data, colWidths=[8*mm, 162*mm])
        check_table.setStyle(TableStyle([
            ("BACKGROUND",    (0, 0), (-1, -1), SUCCESS_BG),
            ("TOPPADDING",    (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING",   (0, 0), (0, 0), 10),
            ("RIGHTPADDING",  (0, 0), (-1, -1), 10),
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("GRID",          (0, 0), (-1, -1), 0.5, colors.HexColor("#bbf7d0")),
        ]))
        elements.append(check_table)
        elements.append(Spacer(1, 3))

    elements.append(Spacer(1, 8))
    return elements


# ── Section: Disclaimer ───────────────────────────────────────────────────────
def build_disclaimer(styles) -> list:
    elements = []
    elements.append(HRFlowable(width="100%", thickness=0.5, color=MID_GREY, spaceAfter=6))
    elements.append(Paragraph(
        "⚠ This report is a simplified summary generated by MedBuddy AI. "
        "It is NOT a substitute for professional medical advice. "
        "Always consult your doctor or pharmacist before making any medical decisions.",
        styles["disclaimer"]
    ))
    return elements


# ── MAIN EXPORT FUNCTION ──────────────────────────────────────────────────────
def generate_pdf_export(result: dict) -> bytes:
    """
    Generates a complete MedBuddy PDF report from the JSON result.

    Args:
        result : The dict returned by gemini_handler

    Returns:
        PDF file as bytes — ready to send as HTTP response
    """
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20*mm,
        leftMargin=20*mm,
        topMargin=18*mm,
        bottomMargin=18*mm,
        title="MedBuddy Medical Summary",
        author="MedBuddy AI"
    )

    styles = build_styles()
    story = []

    story += build_header(styles, result)
    story += build_diagnosis(styles, result)
    story += build_medications(styles, result)
    story += build_side_effects(styles, result)
    story += build_checklist(styles, result)
    story += build_disclaimer(styles)

    doc.build(story)
    return buffer.getvalue()


# ── Quick Test ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    sample = {
        "diagnosis": "You have severe high blood pressure in the arteries of your lungs, general high blood pressure, and your kidney function shows increased creatinine levels.",
        "original_diagnosis": "c/o severe PAH, HTN, increased creatinine",
        "medications": [
            {"name": "Tab Dytor Plus (10)", "dosage": "10 mg", "timing": "Once in the morning", "duration": "30 days"},
            {"name": "Tab Ecosprin (75)",   "dosage": "75 mg", "timing": "Once in the afternoon", "duration": "30 days"},
            {"name": "Tab Atorvas (20)",    "dosage": "20 mg", "timing": "Once at night", "duration": "30 days"},
            {"name": "Tab PAH (20)",        "dosage": "20 mg", "timing": "Morning and night", "duration": "30 days"},
            {"name": "Tab Roulpan DSR",     "dosage": "—",     "timing": "Once in the morning", "duration": "30 days"},
            {"name": "Syp Lylex 2 tsp BD",  "dosage": "2 tsp", "timing": "Twice a day", "duration": "30 days"},
        ],
        "side_effects": [
            {"medicine": "Dytor Plus", "watch_for": ["Dizziness", "Increased urination", "Low blood pressure"], "call_doctor_if": "Severe dehydration or muscle cramps"},
            {"medicine": "Ecosprin",   "watch_for": ["Upset stomach", "Heartburn", "Nausea"], "call_doctor_if": "Unusual bleeding or bruising"},
            {"medicine": "Atorvas",    "watch_for": ["Muscle pain", "Headache", "Nausea"], "call_doctor_if": "Severe muscle pain or dark urine"},
        ],
        "followup_checklist": [
            {"item": "Restrict fluid intake to 1 liter per day", "done": False},
            {"item": "Follow up with doctor in 30 days", "done": False},
        ],
        "family_summary": "Your family member has severe lung and general high blood pressure with kidney issues — they must take all medicines and restrict fluids.",
        "language": "english"
    }

    pdf_bytes = generate_pdf_export(sample)
    with open("test_export.pdf", "wb") as f:
        f.write(pdf_bytes)
    print(f"✅ PDF generated: test_export.pdf ({len(pdf_bytes)//1024} KB)")
