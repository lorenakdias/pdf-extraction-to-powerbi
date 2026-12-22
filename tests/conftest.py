"""Shared fixtures for the extractor tests."""

import sys
from pathlib import Path

# Make `import extractor` work from the tests without installing the package.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def january_pdf():
    return REPO_ROOT / "samples" / "2026-01-monthly-services-report.pdf"


@pytest.fixture
def march_pdf():
    return REPO_ROOT / "samples" / "2026-03-monthly-services-report.pdf"


@pytest.fixture
def all_sample_pdfs():
    return sorted((REPO_ROOT / "samples").glob("*.pdf"))
