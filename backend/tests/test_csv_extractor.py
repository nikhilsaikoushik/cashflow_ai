import pytest

from backend.app.services.statement_processing.csv_extractor import (
    extract_csv_transactions,
    CSVExtractionError
)


def test_extract_valid_csv():
    content = (
        b"Date,Description,Amount\n"
        b"03-12-2026,Amazon,500\n"
        b"04-12-2026,Swiggy,250\n"
    )

    result = extract_csv_transactions(content)

    assert result.total_rows == 2
    assert result.headers == ["Date", "Description", "Amount"]
    assert result.rows[0]["Description"] == "Amazon"


def test_extract_csv_with_empty_rows():
    content = (
        b"Date,Description,Amount\n"
        b"03-12-2026,Amazon,500\n"
        b",,\n"
        b"04-12-2026,Swiggy,250\n"
    )

    result = extract_csv_transactions(content)

    assert result.total_rows == 2


def test_empty_csv():
    with pytest.raises(CSVExtractionError):
        extract_csv_transactions(b"")


def test_csv_without_headers():
    content = b""

    with pytest.raises(CSVExtractionError):
        extract_csv_transactions(content)


def test_csv_with_headers_but_no_transactions():
    content = b"Date,Description,Amount\n"

    with pytest.raises(CSVExtractionError):
        extract_csv_transactions(content)


def test_csv_with_whitespace():
    content = (
        b" Date , Description , Amount \n"
        b"03-12-2026, Amazon , 500 \n"
    )

    result = extract_csv_transactions(content)

    assert result.headers == ["Date", "Description", "Amount"]
    assert result.rows[0]["Description"] == "Amazon"