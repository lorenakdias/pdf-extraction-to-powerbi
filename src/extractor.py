"""Extract monthly outsourced-services data from PDF reports.

The tool reads the monthly PDFs a vendor sends for an outsourced-services
contract, pulls the hours worked and the amounts charged out of the tables,
checks them against the contract limits, and writes tidy files that load
straight into Power BI.

What it flags
-------------
* **Hours above the permitted limit** — any employee who worked more than
  ``PERSON_HOUR_LIMIT`` hours in the month.
* **Service-line hour overrun** — a service line whose total hours pass its
  monthly hour limit.
* **Service-line value overrun** — a service line whose total amount passes
  its monthly value limit.

Usage:
    python -m src.extractor samples/*.pdf --output output
    python src/extractor.py samples/2026-01-monthly-services-report.pdf -o output

Outputs (in the output directory):
    services_detail.csv   one row per employee per month, with overrun flags
    services_summary.csv  one row per service line per month, with totals
    services_report.xlsx  both tables as Excel sheets, same content as the CSVs
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd
import pdfplumber

# Maximum hours one person may work in a month under the contract.
PERSON_HOUR_LIMIT = 176.0

DETAIL_COLUMNS = [
    "month",
    "contract",
    "employee",
    "role",
    "service_line",
    "hours",
    "rate_brl",
    "amount_brl",
    "person_hours_limit",
    "hours_above_limit",
    "excess_hours",
]

SUMMARY_COLUMNS = [
    "month",
    "contract",
    "service_line",
    "total_hours",
    "hour_limit",
    "hours_over_limit",
    "excess_hours",
    "total_amount_brl",
    "value_limit_brl",
    "value_over_limit",
    "excess_amount_brl",
]


def parse_br_number(text: str | None) -> float:
    """Parse a Brazilian-formatted number such as ``7.560,00`` or ``R$ 45,00``.

    Thousands are separated with ``.`` and decimals with ``,`` — the
    opposite of the English format — so both characters have to be handled
    explicitly. Returns 0.0 for empty or unparseable input.
    """
    if text is None:
        return 0.0
    cleaned = str(text).strip().replace("R$", "").replace(" ", "")
    if not cleaned:
        return 0.0
    cleaned = cleaned.replace(".", "").replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def _is_hours_table(header: list[str | None]) -> bool:
    first = " ".join(cell or "" for cell in header).lower()
    return "employee" in first and "hours" in first


def _is_limits_table(header: list[str | None]) -> bool:
    first = " ".join(cell or "" for cell in header).lower()
    return "service line" in first and "limit" in first


def extract_report(pdf_path: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Extract the detail and summary tables from one monthly report PDF.

    Returns ``(detail, summary)`` DataFrames. ``detail`` has one row per
    employee; ``summary`` has one row per service line.
    """
    pdf_path = Path(pdf_path)
    month = ""
    contract = ""
    hours_rows: list[list[str | None]] = []
    limits_rows: list[list[str | None]] = []

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            month_match = re.search(r"Reference month:\s*(.+)", text)
            if month_match:
                month = month_match.group(1).strip()
            contract_match = re.search(r"Contract:\s*(\S+)", text)
            if contract_match:
                contract = contract_match.group(1).strip()

            for table in page.extract_tables() or []:
                if not table:
                    continue
                header = table[0]
                if _is_hours_table(header):
                    hours_rows.extend(table[1:])
                elif _is_limits_table(header):
                    limits_rows.extend(table[1:])

    if not hours_rows:
        raise ValueError(f"No service-hours table found in {pdf_path}")
    if not limits_rows:
        raise ValueError(f"No contract-limits table found in {pdf_path}")

    # --- Detail: one row per employee -------------------------------------
    detail = pd.DataFrame(
        hours_rows,
        columns=["employee", "role", "service_line", "hours", "rate_brl", "amount_brl"],
    )
    detail["hours"] = detail["hours"].map(parse_br_number)
    detail["rate_brl"] = detail["rate_brl"].map(parse_br_number)
    detail["amount_brl"] = detail["amount_brl"].map(parse_br_number)
    detail.insert(0, "month", month)
    detail.insert(1, "contract", contract)
    detail["person_hours_limit"] = PERSON_HOUR_LIMIT
    detail["hours_above_limit"] = detail["hours"] > PERSON_HOUR_LIMIT
    detail["excess_hours"] = (detail["hours"] - PERSON_HOUR_LIMIT).clip(lower=0).round(1)
    detail = detail[DETAIL_COLUMNS]

    # --- Summary: one row per service line --------------------------------
    limits = pd.DataFrame(
        limits_rows,
        columns=["service_line", "hour_limit", "value_limit_brl"],
    )
    limits["hour_limit"] = limits["hour_limit"].map(parse_br_number)
    limits["value_limit_brl"] = limits["value_limit_brl"].map(parse_br_number)

    summary = (
        detail.groupby("service_line", as_index=False)
        .agg(total_hours=("hours", "sum"), total_amount_brl=("amount_brl", "sum"))
        .merge(limits, on="service_line", how="left")
    )
    summary.insert(0, "month", month)
    summary.insert(1, "contract", contract)
    summary["hours_over_limit"] = summary["total_hours"] > summary["hour_limit"]
    summary["excess_hours"] = (summary["total_hours"] - summary["hour_limit"]).clip(lower=0).round(1)
    summary["value_over_limit"] = summary["total_amount_brl"] > summary["value_limit_brl"]
    summary["excess_amount_brl"] = (summary["total_amount_brl"] - summary["value_limit_brl"]).clip(lower=0).round(2)
    summary = summary[SUMMARY_COLUMNS]

    return detail, summary


def run(input_paths: list[str | Path], output_dir: str | Path) -> dict[str, Path]:
    """Extract every PDF in ``input_paths`` and write the output files.

    Returns a dict mapping output names to the paths written.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    details, summaries = [], []
    for path in input_paths:
        detail, summary = extract_report(path)
        details.append(detail)
        summaries.append(summary)

    detail_all = pd.concat(details, ignore_index=True)
    summary_all = pd.concat(summaries, ignore_index=True)

    detail_csv = output_dir / "services_detail.csv"
    summary_csv = output_dir / "services_summary.csv"
    workbook = output_dir / "services_report.xlsx"
    detail_all.to_csv(detail_csv, index=False)
    summary_all.to_csv(summary_csv, index=False)
    with pd.ExcelWriter(workbook, engine="openpyxl") as writer:
        detail_all.to_excel(writer, sheet_name="Detail", index=False)
        summary_all.to_excel(writer, sheet_name="Summary", index=False)

    return {"detail_csv": detail_csv, "summary_csv": summary_csv, "workbook": workbook}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract outsourced-services data from monthly PDF reports."
    )
    parser.add_argument("inputs", nargs="+", help="PDF files (or a directory) to extract.")
    parser.add_argument(
        "--output",
        "-o",
        default="output",
        help="Directory for the CSV and Excel outputs (default: output).",
    )
    args = parser.parse_args(argv)

    pdfs: list[Path] = []
    for given in args.inputs:
        path = Path(given)
        if path.is_dir():
            pdfs.extend(sorted(path.glob("*.pdf")))
        elif path.suffix.lower() == ".pdf":
            pdfs.append(path)
    if not pdfs:
        print("No PDF files found.", file=sys.stderr)
        return 1

    outputs = run(pdfs, args.output)

    detail = pd.read_csv(outputs["detail_csv"])
    summary = pd.read_csv(outputs["summary_csv"])
    print(f"Processed {len(pdfs)} report(s): {', '.join(p.name for p in pdfs)}")
    print(f"Detail rows: {len(detail)} | Summary rows: {len(summary)}")
    print(f"Employees above the {PERSON_HOUR_LIMIT:.0f}h limit: {int(detail['hours_above_limit'].sum())}")
    print(f"Service lines over the hour limit: {int(summary['hours_over_limit'].sum())}")
    print(f"Service lines over the value limit: {int(summary['value_over_limit'].sum())}")
    for name, path in outputs.items():
        print(f"{name}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
