import pytest

from io import BytesIO
from fastapi import UploadFile

from backend.app.services.statement_processing.file_validator import (
    validate_statement_file,
    FileValidationError
)


@pytest.mark.asyncio
async def test_valid_csv():

    content = b"Date,Description,Amount\n03-12-2026,Amazon,500\n"

    upload = UploadFile(
        filename="statement.csv",
        file=BytesIO(content)
    )

    result = await validate_statement_file(upload)

    assert result.is_valid is True
    assert result.file_format == "CSV"


@pytest.mark.asyncio
async def test_invalid_extension():

    upload = UploadFile(
        filename="statement.exe",
        file=BytesIO(b"invalid content")
    )

    with pytest.raises(FileValidationError):

        await validate_statement_file(upload)


@pytest.mark.asyncio
async def test_empty_file():

    upload = UploadFile(
        filename="statement.csv",
        file=BytesIO(b"")
    )

    with pytest.raises(FileValidationError):

        await validate_statement_file(upload)


@pytest.mark.asyncio
async def test_fake_pdf():

    upload = UploadFile(
        filename="statement.pdf",
        file=BytesIO(b"This is not a PDF")
    )

    with pytest.raises(FileValidationError):

        await validate_statement_file(upload)


@pytest.mark.asyncio
async def test_file_size_limit():

    content = b"A" * (30 * 1024 * 1024 + 1)

    upload = UploadFile(
        filename="large.csv",
        file=BytesIO(content)
    )

    with pytest.raises(FileValidationError):

        await validate_statement_file(upload)