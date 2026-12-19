"""PDF report generator for Crop Disease and Soil/Crop Recommendations using ReportLab."""

from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="KrishiTitle",
            parent=styles["Heading1"],
            fontSize=18,
            textColor=colors.HexColor("#143927"),
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="KrishiHeading",
            parent=styles["Heading2"],
            fontSize=13,
            textColor=colors.HexColor("#256c46"),
            spaceBefore=10,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="KrishiBody",
            parent=styles["BodyText"],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#1e293b"),
        )
    )
    return styles


def generate_disease_report_pdf(prediction: dict[str, Any], treatment: dict[str, Any]) -> bytes:
    """Generate a downloadable PDF report for a crop disease prediction."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm)
    styles = _build_styles()
    elements = []

    elements.append(Paragraph("KrishiAI — Crop Disease Diagnosis & Treatment Report", styles["KrishiTitle"]))
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    elements.append(Paragraph(f"Generated: {generated_at}", styles["KrishiBody"]))
    elements.append(Spacer(1, 12))

    summary_rows = [
        ["Crop", str(prediction.get("crop", "Unknown"))],
        ["Predicted Condition", str(prediction.get("disease", "Unknown"))],
        ["Confidence", f"{float(prediction.get('confidence', 0.0)) * 100:.2f}%"],
        ["Low Confidence Warning", "Yes" if prediction.get("low_confidence") else "No"],
        ["Model Used", str(prediction.get("model_name", "EfficientNetB0"))],
    ]
    table = Table(summary_rows, colWidths=[5.5 * cm, 11 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f8f4")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1e293b")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#bcdfc9")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 12))

    sections = [
        ("Disease Description", treatment.get("description", "")),
        ("Symptoms", ", ".join(treatment.get("symptoms", [])) if isinstance(treatment.get("symptoms"), list) else treatment.get("symptoms", "")),
        ("Prevention Methods", treatment.get("prevention", [])),
        ("Cultural & Biological Control", treatment.get("cultural_biological_control", [])),
        ("Organic Treatment Options", treatment.get("organic_treatments", [])),
        ("Verified Chemical Control Guidance", treatment.get("chemical_control", [])),
        ("Safety Precautions", treatment.get("safety_precautions", [])),
        ("When to Consult an Agricultural Expert", treatment.get("expert_consultation", "")),
    ]

    for title, body in sections:
        if not body:
            continue
        elements.append(Paragraph(title, styles["KrishiHeading"]))
        if isinstance(body, list):
            for item in body:
                elements.append(Paragraph(f"• {item}", styles["KrishiBody"]))
        else:
            elements.append(Paragraph(str(body), styles["KrishiBody"]))

    elements.append(Spacer(1, 14))
    elements.append(
        Paragraph(
            "Disclaimer: Always verify chemical labels and consult your local Krishi Vigyan Kendra (KVK) "
            "or agriculture officer before applying crop protection inputs.",
            styles["KrishiBody"],
        )
    )

    doc.build(elements)
    return buffer.getvalue()


def generate_crop_report_pdf(recommendation: dict[str, Any]) -> bytes:
    """Generate a downloadable PDF report for a soil & crop recommendation."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm)
    styles = _build_styles()
    elements = []

    elements.append(Paragraph("KrishiAI — Soil & Crop Recommendation Report", styles["KrishiTitle"]))
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    elements.append(Paragraph(f"Generated: {generated_at}", styles["KrishiBody"]))
    elements.append(Spacer(1, 12))

    inputs = recommendation.get("inputs", {})
    input_rows = [
        ["Nitrogen (N)", f"{inputs.get('N', '-')} kg/ha"],
        ["Phosphorus (P)", f"{inputs.get('P', '-')} kg/ha"],
        ["Potassium (K)", f"{inputs.get('K', '-')} kg/ha"],
        ["Soil pH", str(inputs.get("ph", "-"))],
        ["Temperature", f"{inputs.get('temperature', '-')} °C"],
        ["Humidity", f"{inputs.get('humidity', '-')} %"],
        ["Rainfall", f"{inputs.get('rainfall', '-')} mm"],
    ]
    table = Table(input_rows, colWidths=[6 * cm, 10.5 * cm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f8f4")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#bcdfc9")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 12))

    elements.append(Paragraph("Top Recommended Crops (Indicative)", styles["KrishiHeading"]))
    for item in recommendation.get("top_crops", []):
        elements.append(
            Paragraph(
                f"• <b>{item.get('crop', '').title()}</b> — Model Probability: {float(item.get('probability', 0.0)) * 100:.1f}%",
                styles["KrishiBody"],
            )
        )

    explanation = recommendation.get("explanation", "")
    if explanation:
        elements.append(Paragraph("Agronomic Explanation", styles["KrishiHeading"]))
        elements.append(Paragraph(str(explanation), styles["KrishiBody"]))

    cultivation = recommendation.get("cultivation_guide", {})
    if cultivation:
        elements.append(Paragraph("Basic Cultivation Information", styles["KrishiHeading"]))
        for k, v in cultivation.items():
            elements.append(Paragraph(f"• <b>{k.replace('_', ' ').title()}:</b> {v}", styles["KrishiBody"]))

    elements.append(Spacer(1, 14))
    elements.append(
        Paragraph(
            "Note: These recommendations are indicative based on soil & climate model patterns. "
            "Validate with local irrigation availability, market demand, and your regional agriculture officer.",
            styles["KrishiBody"],
        )
    )

    doc.build(elements)
    return buffer.getvalue()
