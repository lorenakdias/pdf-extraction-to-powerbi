"""Generate the fictional sample PDFs used by this repo.

The PDFs mimic a monthly outsourced-services report: one table with the
hours each employee worked (and what was charged for them) and one table
with the contract limits for each service line.

All names, companies and numbers are fictional. The fixtures exist so the
extractor can be run and tested without any real client data.

Usage:
    python scripts/generate_samples.py
    python scripts/generate_samples.py --out samples
"""

from __future__ import annotations

import argparse
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# ---------------------------------------------------------------------------
# Fictional data
# ---------------------------------------------------------------------------

CLIENT = "Meridian Industrial Group"
VENDOR = "Atlas Facility Services Ltda."
CONTRACT = "CT-2025-0147"

# Service line -> (monthly hour limit, monthly value limit in BRL)
LIMITS = {
    "Cleaning": (420, 18_900.00),
    "Maintenance": (320, 22_400.00),
    "Security": (520, 20_800.00),
}

# (employee, role, service line, hours, rate in BRL/h) per reference month.
MONTHS = {
    "2026-01": [
        ("Ana Souza", "Cleaner", "Cleaning", 168.0, 45.00),
        ("Bruno Lima", "Cleaner", "Cleaning", 176.0, 45.00),
        ("Carla Mendes", "Cleaner", "Cleaning", 184.0, 45.00),
        ("Diego Rocha", "Technician", "Maintenance", 172.0, 70.00),
        ("Elisa Prado", "Technician", "Maintenance", 188.0, 70.00),
        ("Fabio Nunes", "Supervisor", "Maintenance", 160.0, 85.00),
        ("Gabriela Reis", "Guard", "Security", 176.0, 40.00),
        ("Hugo Alves", "Guard", "Security", 192.0, 40.00),
        ("Igor Santos", "Guard", "Security", 180.0, 40.00),
    ],
    "2026-02": [
        ("Ana Souza", "Cleaner", "Cleaning", 160.0, 45.00),
        ("Bruno Lima", "Cleaner", "Cleaning", 176.0, 45.00),
        ("Carla Mendes", "Cleaner", "Cleaning", 172.0, 45.00),
        ("Diego Rocha", "Technician", "Maintenance", 150.0, 70.00),
        ("Elisa Prado", "Technician", "Maintenance", 160.0, 70.00),
        ("Gabriela Reis", "Guard", "Security", 176.0, 40.00),
        ("Hugo Alves", "Guard", "Security", 176.0, 40.00),
        ("Igor Santos", "Guard", "Security", 176.0, 40.00),
    ],
    "2026-03": [
        ("Ana Souza", "Cleaner", "Cleaning", 132.0, 45.00),
        ("Bruno Lima", "Cleaner", "Cleaning", 140.0, 45.00),
        ("Carla Mendes", "Cleaner", "Cleaning", 144.0, 45.00),
        ("Diego Rocha", "Technician", "Maintenance", 150.0, 70.00),
        ("Elisa Prado", "Technician", "Maintenance", 158.0, 70.00),
        ("Gabriela Reis", "Guard", "Security", 168.0, 40.00),
        ("Hugo Alves", "Guard", "Security", 172.0, 40.00),
        ("Igor Santos", "Guard", "Security", 176.0, 40.00),
    ],
}

MONTH_LABELS = {
    "2026-01": "January 2026",
    "2026-02": "February 2026",
    "2026-03": "March 2026",
}


def br_money(value: float) -> str:
    """Format a number the Brazilian way: 7.560,00."""
    return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def br_hours(value: float) -> str:
    """Format hours with one decimal, Brazilian style: 168,0."""
    return f"{value:.1f}".replace(".", ",")


TABLE_STYLE = TableStyle(
    [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3864")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef2f8")]),
        ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
)


def build_pdf(month: str, out_path: Path) -> None:
    """Build one monthly report PDF."""
    rows = MONTHS[month]
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=f"Monthly Outsourced Services Report - {MONTH_LABELS[month]}",
        author=VENDOR,
    )

    story = [
        Paragraph("Monthly Outsourced Services Report", styles["Title"]),
        Paragraph(f"Reference month: {MONTH_LABELS[month]}", styles["Normal"]),
        Paragraph(f"Client: {CLIENT}", styles["Normal"]),
        Paragraph(f"Vendor: {VENDOR}", styles["Normal"]),
        Paragraph(f"Contract: {CONTRACT}", styles["Normal"]),
        Spacer(1, 12),
        Paragraph("Service hours", styles["Heading2"]),
    ]

    hours_data = [["Employee", "Role", "Service line", "Hours", "Rate (R$/h)", "Amount (R$)"]]
    for employee, role, line, hours, rate in rows:
        hours_data.append(
            [
                employee,
                role,
                line,
                br_hours(hours),
                br_money(rate),
                br_money(hours * rate),
            ]
        )
    story.append(Table(hours_data, style=TABLE_STYLE, repeatRows=1))
    story.append(Spacer(1, 12))
    story.append(Paragraph("Contract limits", styles["Heading2"]))

    limits_data = [["Service line", "Monthly hour limit", "Monthly value limit (R$)"]]
    for line, (hour_limit, value_limit) in LIMITS.items():
        limits_data.append([line, str(hour_limit), br_money(value_limit)])
    story.append(Table(limits_data, style=TABLE_STYLE, repeatRows=1))
    story.append(Spacer(1, 12))
    story.append(
        Paragraph(
            "All data in this document is fictional and was generated for "
            "demonstration purposes only.",
            styles["Normal"],
        )
    )

    doc.build(story)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate fictional sample PDFs.")
    parser.add_argument(
        "--out",
        default="samples",
        help="Output directory for the PDFs (default: samples).",
    )
    args = parser.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    for month in sorted(MONTHS):
        path = out_dir / f"{month}-monthly-services-report.pdf"
        build_pdf(month, path)
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
