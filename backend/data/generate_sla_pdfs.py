"""Run once to generate synthetic vendor SLA PDFs in backend/data/sla_pdfs/."""
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.units import inch

OUTPUT_DIR = Path(__file__).parent / "sla_pdfs"
OUTPUT_DIR.mkdir(exist_ok=True)

VENDORS = [
    {
        "vendor_id": "vendor_acme",
        "vendor_name": "Acme Logistics Ltd",
        "agreement_date": "January 1, 2024",
        "claim_window_days": 30,
        "max_claim_electronics": 15000,
        "max_claim_general": 5000,
        "eligible_damage": ["water damage", "crush damage", "torn label", "broken seal",
                            "physical impact", "missing items"],
        "excluded_damage": ["normal wear and tear", "pre-existing damage", "improper packaging by shipper"],
        "required_evidence": ["photographs of damage", "signed Bill of Lading", "packing slip",
                              "damage report form DA-7", "third-party inspection report for claims > $5000"],
        "liability_cap_pct": 80,
    },
    {
        "vendor_id": "vendor_beta",
        "vendor_name": "Beta Freight Co",
        "agreement_date": "March 15, 2024",
        "claim_window_days": 45,
        "max_claim_electronics": 10000,
        "max_claim_general": 8000,
        "eligible_damage": ["water damage", "crush damage", "temperature damage",
                            "missing items", "wrong items delivered"],
        "excluded_damage": ["cosmetic damage only", "damage due to acts of God",
                            "damage not reported within claim window"],
        "required_evidence": ["video or photographic evidence within 24 hours",
                              "original purchase order", "inventory count verification",
                              "carrier damage report"],
        "liability_cap_pct": 75,
    },
    {
        "vendor_id": "vendor_gamma",
        "vendor_name": "Gamma Supply Chain",
        "agreement_date": "June 1, 2024",
        "claim_window_days": 21,
        "max_claim_electronics": 20000,
        "max_claim_general": 6000,
        "eligible_damage": ["water damage", "fire damage", "crush damage", "theft",
                            "contamination", "broken packaging", "label damage"],
        "excluded_damage": ["minor scuffs not affecting function", "repaired damage",
                            "damage caused by recipient mishandling"],
        "required_evidence": ["timestamped photos or video at time of receipt",
                              "completed claim form GS-C01", "PO number and tracking number",
                              "independent adjuster report for claims > $10000"],
        "liability_cap_pct": 90,
    },
]


def build_pdf(vendor: dict) -> None:
    output_path = OUTPUT_DIR / f"{vendor['vendor_id']}_sla.pdf"
    doc = SimpleDocTemplate(str(output_path), pagesize=letter,
                            topMargin=inch, bottomMargin=inch,
                            leftMargin=inch, rightMargin=inch)

    styles = getSampleStyleSheet()
    h1 = styles["Heading1"]
    h2 = styles["Heading2"]
    body = styles["BodyText"]
    body.spaceAfter = 6

    bullet_style = ParagraphStyle("Bullet", parent=body, leftIndent=20,
                                  bulletIndent=10, spaceAfter=4)

    content = []

    content.append(Paragraph(f"VENDOR SERVICE LEVEL AGREEMENT", h1))
    content.append(Paragraph(f"Vendor: {vendor['vendor_name']}", body))
    content.append(Paragraph(f"Vendor ID: {vendor['vendor_id']}", body))
    content.append(Paragraph(f"Agreement Date: {vendor['agreement_date']}", body))
    content.append(Paragraph("Governing Jurisdiction: United States (Federal)", body))
    content.append(Spacer(1, 0.2 * inch))

    content.append(Paragraph("1. PURPOSE AND SCOPE", h2))
    content.append(Paragraph(
        f"This Service Level Agreement (SLA) governs the liability of {vendor['vendor_name']} "
        f"with respect to freight damage, loss, and reconciliation claims arising from shipments "
        f"delivered under active Purchase Orders. This SLA applies to all in-transit and delivered "
        f"shipments handled by or on behalf of {vendor['vendor_name']}.",
        body))
    content.append(Spacer(1, 0.15 * inch))

    content.append(Paragraph("2. DAMAGE LIABILITY", h2))
    content.append(Paragraph(
        f"{vendor['vendor_name']} accepts liability for the following categories of transit damage, "
        f"subject to the claim submission conditions described in Section 4:",
        body))
    for dmg in vendor["eligible_damage"]:
        content.append(Paragraph(f"• {dmg.title()}", bullet_style))
    content.append(Spacer(1, 0.1 * inch))
    content.append(Paragraph("The following damage types are EXCLUDED from liability:", body))
    for exc in vendor["excluded_damage"]:
        content.append(Paragraph(f"• {exc.title()}", bullet_style))
    content.append(Spacer(1, 0.15 * inch))

    content.append(Paragraph("3. MAXIMUM CLAIM VALUE", h2))
    content.append(Paragraph(
        f"Maximum claim values per shipment event are as follows:", body))
    content.append(Paragraph(
        f"• Electronics and high-value items (Category: ELEC): "
        f"USD {vendor['max_claim_electronics']:,}", bullet_style))
    content.append(Paragraph(
        f"• General merchandise and appliances: "
        f"USD {vendor['max_claim_general']:,}", bullet_style))
    content.append(Paragraph(
        f"• Maximum reimbursement as percentage of PO value: "
        f"{vendor['liability_cap_pct']}%", bullet_style))
    content.append(Spacer(1, 0.15 * inch))

    content.append(Paragraph("4. CLAIM ELIGIBILITY AND SUBMISSION WINDOW", h2))
    content.append(Paragraph(
        f"Claims must be submitted within {vendor['claim_window_days']} calendar days of the "
        f"confirmed delivery date. Claims submitted after this window will be automatically "
        f"rejected. The claim submission date is determined by the timestamp on the completed "
        f"claim form received by {vendor['vendor_name']}'s claims department.",
        body))
    content.append(Spacer(1, 0.15 * inch))

    content.append(Paragraph("5. REQUIRED EVIDENCE FOR CLAIM APPROVAL", h2))
    content.append(Paragraph(
        "The following documentation must accompany any claim submission. Incomplete submissions "
        "will be returned without review:", body))
    for i, ev in enumerate(vendor["required_evidence"], 1):
        content.append(Paragraph(f"{i}. {ev.capitalize()}", bullet_style))
    content.append(Spacer(1, 0.15 * inch))

    content.append(Paragraph("6. PROCESSING AND RESOLUTION TIMELINE", h2))
    content.append(Paragraph(
        f"Upon receipt of a complete claim with all required evidence, {vendor['vendor_name']} "
        f"will acknowledge receipt within 3 business days and provide a resolution decision "
        f"within 15 business days. Complex claims requiring third-party inspection may require "
        f"up to 30 business days.",
        body))
    content.append(Spacer(1, 0.15 * inch))

    content.append(Paragraph("7. DISPUTE RESOLUTION", h2))
    content.append(Paragraph(
        f"Any dispute arising from this SLA shall first be subject to good-faith negotiation "
        f"between the parties for a period of 30 days. If unresolved, disputes shall be submitted "
        f"to binding arbitration under the rules of the American Arbitration Association.",
        body))

    doc.build(content)
    print(f"Generated: {output_path}")


if __name__ == "__main__":
    for v in VENDORS:
        build_pdf(v)
    print("All SLA PDFs generated successfully.")
