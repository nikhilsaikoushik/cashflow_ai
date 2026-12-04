import pytest
import pymupdf

from backend.app.services.statement_processing.pdf_extractor import (
    extract_pdf_text,
    PDFExtractionError
)


def create_test_pdf():
    document = pymupdf.open()

    page = document.new_page()
    page.insert_text(
        (50, 50),
        "PhonePe Transaction Statement"
    )

    page.insert_text(
        (50, 100),
        "Paid to Amazon DEBIT INR 500"
    )

    content = document.tobytes()
    document.close()

    return content


def test_extract_valid_pdf():

    content = create_test_pdf()

    result = extract_pdf_text(content)

    assert result.page_count == 1
    assert len(result.page_texts) == 1
    assert "PhonePe Transaction Statement" in result.full_text


def test_extract_multiple_pages():

    document = pymupdf.open()

    page1 = document.new_page()
    page1.insert_text((50, 50), "Transaction Page One")

    page2 = document.new_page()
    page2.insert_text((50, 50), "Transaction Page Two")

    content = document.tobytes()
    document.close()

    result = extract_pdf_text(content)

    assert result.page_count == 2
    assert len(result.page_texts) == 2
    assert "Transaction Page One" in result.page_texts[0]
    assert "Transaction Page Two" in result.page_texts[1]


def test_empty_pdf_content():

    with pytest.raises(PDFExtractionError):
        extract_pdf_text(b"")


def test_invalid_pdf():

    with pytest.raises(PDFExtractionError):
        extract_pdf_text(b"This is not a PDF")


def test_pdf_without_selectable_text():

    document = pymupdf.open()
    document.new_page()

    content = document.tobytes()
    document.close()

    with pytest.raises(PDFExtractionError):
        extract_pdf_text(content)