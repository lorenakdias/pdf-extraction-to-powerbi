# PDF extraction for outsourced-services reports

Every month, three PDFs of about 60 pages arrived with the data of an
outsourced-services contract: who worked, how many hours, and what was
charged. Pulling that data out by hand took **2 days**. This tool does it in
**20 minutes** and produces tidy files that load straight into Power BI.

> **A note on what this repo is.** This is a public reconstruction of the
> workflow I built at Grant Thornton Brazil, rebuilt from scratch with
> **fictional data**. It contains no real client data and no client names.
> The sample PDFs were generated for this repo (see
> `scripts/generate_samples.py`); the real reports stay with the client.

## What it does

1. Reads the monthly PDFs with [pdfplumber](https://github.com/jsvine/pdfplumber)
   and extracts the two tables in each report: service hours per employee and
   the contract limits per service line.
2. Cleans the data. The PDFs use the Brazilian number format (`7.560,00`),
   so thousands separators and decimal commas are parsed explicitly.
3. Checks the numbers against the contract:
   - **Hours above the permitted limit** — an employee who worked more than
     176 hours in the month.
   - **Service-line hour overrun** — a line whose total hours pass its
     monthly hour limit.
   - **Service-line value overrun** — a line whose total amount passes its
     monthly value limit.
4. Writes tidy outputs ready for Power BI:
   - `services_detail.csv` — one row per employee per month, with the
     overrun flags.
   - `services_summary.csv` — one row per service line per month, with
     totals and the overrun flags.
   - `services_report.xlsx` — both tables as Excel sheets.

In the real job, the summary fed the Power BI dashboard used in the monthly
stakeholder meeting: overruns in value or hours, and hours worked above the
permitted limit, flagged before the meeting instead of discovered in it.

## Quickstart

```bash
git clone https://github.com/lorenakdias/pdf-extraction-to-powerbi.git
cd pdf-extraction-to-powerbi

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python src/extractor.py samples/ -o output
```

Output:

```
Processed 3 report(s): 2026-01-monthly-services-report.pdf, ...
Detail rows: 25 | Summary rows: 9
Employees above the 176h limit: 4
Service lines over the hour limit: 5
Service lines over the value limit: 5
```

Single file works too:

```bash
python src/extractor.py samples/2026-01-monthly-services-report.pdf -o output
```

## Sample data

`samples/` holds three short reports (January–March 2026) generated with
fictional companies, people and numbers. They are a few pages each — the real
reports were about 60 pages; the structure is the same, only shorter. January
is a bad month (every service line over its limits), February is mixed, March
is clean, so the flags are easy to check by eye.

Regenerate them any time:

```bash
pip install -r requirements-dev.txt
python scripts/generate_samples.py
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

5 tests: extraction finds the expected rows, Brazilian number parsing,
amounts match hours × rate, overrun flagging (January vs. March), and the
end-to-end CLI output (CSV columns and Excel sheets).

## Project layout

```
├── src/
│   └── extractor.py          # the CLI: extract, clean, flag, write outputs
├── scripts/
│   └── generate_samples.py   # builds the fictional sample PDFs
├── samples/                  # 3 fictional monthly reports (Jan–Mar 2026)
├── tests/
│   └── test_extractor.py     # 5 tests
├── requirements.txt          # runtime deps: pdfplumber, pandas, openpyxl
└── requirements-dev.txt      # + pytest and reportlab (samples and tests)
```

## Tech

Python 3.12 · pdfplumber · pandas · openpyxl · pytest · reportlab (samples only)
