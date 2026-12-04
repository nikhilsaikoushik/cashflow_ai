from dataclasses import dataclass

import pymupdf


@dataclass
class PDFExtractionResult:
    page_texts: list[str]
    full_text: str
    page_count: int


class PDFExtractionError(Exception):
    pass


def extract_pdf_text(content: bytes) -> PDFExtractionResult:

    if not content:
        raise PDFExtractionError("PDF file is empty.")

    try:
        with pymupdf.open(
            stream=content,
            filetype="pdf"
        ) as document:

            if document.needs_pass:
                raise PDFExtractionError(
                    "Password-protected PDFs are not supported."
                )

            if document.page_count == 0:
                raise PDFExtractionError(
                    "PDF contains no pages."
                )

            page_texts = []

            for page in document:
                text = page.get_text("text").strip()
                page_texts.append(text)

            if not any(page_texts):
                raise PDFExtractionError(
                    "No selectable text found. "
                    "Scanned PDFs are not supported currently."
                )

            full_text = "\n\n".join(page_texts)

            return PDFExtractionResult(
                page_texts=page_texts,
                full_text=full_text,
                page_count=document.page_count
            )

    except PDFExtractionError:
        raise

    except Exception as error:
        raise PDFExtractionError(
            "PDF is corrupted or could not be extracted."
        ) from error