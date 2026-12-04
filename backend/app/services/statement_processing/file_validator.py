import csv
import io

from dataclasses import dataclass
from pathlib import Path

import pymupdf

from fastapi import UploadFile


# ==========================================
# CONFIGURATION
# ==========================================

MAX_FILE_SIZE_MB = 30

MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

SUPPORTED_EXTENSIONS = {".csv", ".pdf"}

CHUNK_SIZE = 1024 * 1024  # 1 MB


# ==========================================
# VALIDATION RESULT
# ==========================================

@dataclass
class FileValidationResult:

    filename: str
    file_format: str
    file_size: int
    is_valid: bool
    message: str


# ==========================================
# CUSTOM VALIDATION ERROR
# ==========================================

class FileValidationError(Exception):
    pass


# ==========================================
# MAIN VALIDATOR
# ==========================================

async def validate_statement_file(
    file: UploadFile
) -> FileValidationResult:

    filename = file.filename

    # Check filename
    if not filename:
        raise FileValidationError(
            "Filename is missing."
        )

    # Check extension
    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise FileValidationError(
            "Unsupported file format. Only CSV and PDF are accepted."
        )

    # Read file in controlled chunks
    content = bytearray()

    while True:

        chunk = await file.read(CHUNK_SIZE)

        if not chunk:
            break

        content.extend(chunk)

        if len(content) > MAX_FILE_SIZE_BYTES:

            raise FileValidationError(
                "File exceeds the maximum allowed size of 30 MB."
            )

    # Reset upload pointer
    await file.seek(0)

    # Check empty file
    if not content:

        raise FileValidationError(
            "Uploaded file is empty."
        )

    file_size = len(content)

    # Validate based on extension
    if extension == ".pdf":

        validate_pdf(bytes(content))

    elif extension == ".csv":

        validate_csv(bytes(content))

    return FileValidationResult(
        filename=filename,
        file_format=extension.lstrip(".").upper(),
        file_size=file_size,
        is_valid=True,
        message="File validation successful."
    )


# ==========================================
# PDF VALIDATION
# ==========================================

def validate_pdf(content: bytes) -> None:

    # Check PDF signature
    if not content.startswith(b"%PDF-"):

        raise FileValidationError(
            "Invalid PDF file signature."
        )

    try:

        document = pymupdf.open(
            stream=content,
            filetype="pdf"
        )

        # Reject empty PDFs
        if document.page_count == 0:

            raise FileValidationError(
                "PDF contains no pages."
            )

        # Reject password-protected PDFs
        if document.needs_pass:

            raise FileValidationError(
                "Password-protected PDFs are not supported."
            )

        # Check whether pages are readable
        for page in document:

            page.get_text()

        document.close()

    except FileValidationError:

        raise

    except Exception as error:

        raise FileValidationError(
            "PDF is corrupted or unreadable."
        ) from error


# ==========================================
# CSV VALIDATION
# ==========================================

def validate_csv(content: bytes) -> None:

    # Reject binary content
    if b"\x00" in content:

        raise FileValidationError(
            "CSV contains invalid binary data."
        )

    # Detect supported text encoding
    text_content = None

    for encoding in ("utf-8-sig", "cp1252"):

        try:

            text_content = content.decode(encoding)
            break

        except UnicodeDecodeError:

            continue

    if text_content is None:

        raise FileValidationError(
            "CSV encoding is not supported."
        )

    try:

        csv_reader = csv.reader(
            io.StringIO(text_content)
        )

        # Check whether CSV contains at least one row
        rows = list(csv_reader)

        if not rows:

            raise FileValidationError(
                "CSV contains no records."
            )

        # Reject completely blank CSV files
        if not any(
            any(cell.strip() for cell in row)
            for row in rows
        ):

            raise FileValidationError(
                "CSV contains no meaningful data."
            )

    except csv.Error as error:

        raise FileValidationError(
            "CSV structure is invalid."
        ) from error