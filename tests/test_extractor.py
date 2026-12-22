"""Tests for the PDF extractor.

Run with:  pytest
"""

import pandas as pd

from extractor import DETAIL_COLUMNS, SUMMARY_COLUMNS, extract_report, parse_br_number, run


def test_extraction_finds_all_rows(january_pdf):
    """The January report has 9 employees and 3 service lines."""
    detail, summary = extract_report(january_pdf)

    assert len(detail) == 9
    assert len(summary) == 3
    assert set(detail["employee"]) == {
        "Ana Souza",
        "Bruno Lima",
        "Carla Mendes",
        "Diego Rocha",
        "Elisa Prado",
        "Fabio Nunes",
        "Gabriela Reis",
        "Hugo Alves",
        "Igor Santos",
    }
    assert set(summary["service_line"]) == {"Cleaning", "Maintenance", "Security"}


def test_brazilian_number_parsing():
    """Amounts use the Brazilian format: dots for thousands, comma for decimals."""
    assert parse_br_number("7.560,00") == 7560.0
    assert parse_br_number("R$ 45,00") == 45.0
    assert parse_br_number("168,0") == 168.0
    assert parse_br_number("420") == 420.0
    assert parse_br_number("") == 0.0
    assert parse_br_number(None) == 0.0


def test_amounts_match_hours_times_rate(january_pdf):
    """Every amount in the report equals hours x rate, parsed correctly."""
    detail, _ = extract_report(january_pdf)

    ana = detail[detail["employee"] == "Ana Souza"].iloc[0]
    assert ana["hours"] == 168.0
    assert ana["rate_brl"] == 45.0
    assert ana["amount_brl"] == 7560.0
    assert (detail["hours"] * detail["rate_brl"]).round(2).equals(detail["amount_brl"].round(2))


def test_overrun_flagging(january_pdf, march_pdf):
    """January overruns on every line; March is a clean month."""
    jan_detail, jan_summary = extract_report(january_pdf)
    mar_detail, mar_summary = extract_report(march_pdf)

    # Per-person: 176h is the permitted limit.
    carla = jan_detail[jan_detail["employee"] == "Carla Mendes"].iloc[0]
    assert bool(carla["hours_above_limit"]) is True
    assert carla["excess_hours"] == 8.0
    assert mar_detail["hours_above_limit"].sum() == 0

    # Per service line, January: Cleaning 528h vs 420h, R$23,760 vs R$18,900.
    cleaning = jan_summary[jan_summary["service_line"] == "Cleaning"].iloc[0]
    assert cleaning["total_hours"] == 528.0
    assert bool(cleaning["hours_over_limit"]) is True
    assert cleaning["excess_hours"] == 108.0
    assert cleaning["total_amount_brl"] == 23760.0
    assert bool(cleaning["value_over_limit"]) is True
    assert cleaning["excess_amount_brl"] == 4860.0

    # March: nothing over any limit.
    assert mar_summary["hours_over_limit"].sum() == 0
    assert mar_summary["value_over_limit"].sum() == 0


def test_cli_writes_expected_outputs(all_sample_pdfs, tmp_path):
    """End-to-end run writes the CSVs and the workbook with the right columns."""
    outputs = run(all_sample_pdfs, tmp_path)

    detail = pd.read_csv(outputs["detail_csv"])
    summary = pd.read_csv(outputs["summary_csv"])
    assert list(detail.columns) == DETAIL_COLUMNS
    assert list(summary.columns) == SUMMARY_COLUMNS
    assert len(detail) == 25  # 9 + 8 + 8 employees across the three months
    assert len(summary) == 9  # 3 service lines x 3 months

    workbook = pd.ExcelFile(outputs["workbook"])
    assert workbook.sheet_names == ["Detail", "Summary"]
