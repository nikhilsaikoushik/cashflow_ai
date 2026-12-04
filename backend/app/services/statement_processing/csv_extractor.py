import csv
import io

from dataclasses import dataclass


@dataclass
class CSVExtractionResult:
    headers: list[str]
    rows: list[dict[str, str]]
    total_rows: int


class CSVExtractionError(Exception):
    pass


def extract_csv_transactions(content: bytes) -> CSVExtractionResult:
    """
    Extract headers and transaction rows from a CSV statement.

    This function does not interpret bank-specific columns.
    It only extracts the raw CSV data.
    """

    if not content:
        raise CSVExtractionError("CSV file is empty.")

    # Detect supported encoding
    text_content = None

    for encoding in ("utf-8-sig", "cp1252"):
        try:
            text_content = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    if text_content is None:
        raise CSVExtractionError("Unsupported CSV encoding.")

    try:
        reader = csv.DictReader(io.StringIO(text_content))

        if not reader.fieldnames:
            raise CSVExtractionError("CSV headers are missing.")

        headers = [
            header.strip() if header else ""
            for header in reader.fieldnames
        ]

        if not any(headers):
            raise CSVExtractionError("CSV headers are invalid.")

        rows = []

        for row in reader:
            cleaned_row = {
                str(key).strip(): (value.strip() if value else "")
                for key, value in row.items()
                if key is not None
            }

            if any(cleaned_row.values()):
                rows.append(cleaned_row)

        if not rows:
            raise CSVExtractionError(
                "CSV contains headers but no transaction records."
            )

        return CSVExtractionResult(
            headers=headers,
            rows=rows,
            total_rows=len(rows)
        )

    except csv.Error as error:
        raise CSVExtractionError(
            "Unable to read CSV structure."
        ) from error