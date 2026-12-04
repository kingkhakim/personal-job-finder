"""CV parser for Personal Job Finder AI.

Extracts raw text from PDF (via PyMuPDF) and DOCX (via python-docx) resumes.
No OCR is implemented. Scanned/image-only PDFs will return empty text.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import fitz  # PyMuPDF
from docx import Document  # python-docx

SUPPORTED_EXTENSIONS = {".pdf", ".docx"}


class CVParserError(Exception):
    """Base exception for CV parser errors."""


class UnsupportedFileExtensionError(CVParserError):
    """Raised when the file extension is not supported."""


class EmptyDocumentError(CVParserError):
    """Raised when the document contains no extractable text."""


def validate_file_extension(file_path: str | Path) -> None:
    """Validate that the file has a supported extension.

    Args:
        file_path: Path to the CV file.

    Raises:
        UnsupportedFileExtensionError: If the extension is not .pdf or .docx.
    """
    path = Path(file_path)
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileExtensionError(
            f"Unsupported file extension '{path.suffix}'. "
            f"Supported extensions: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )


def extract_pdf_text(file_path: str | Path) -> str:
    """Extract text from a PDF file using PyMuPDF.

    Args:
        file_path: Path to the PDF file.

    Returns:
        Extracted text as a single string. May be empty for scanned/image PDFs.

    Raises:
        CVParserError: If the file cannot be opened or read.
    """
    path = Path(file_path)
    try:
        doc = fitz.open(str(path))
    except Exception as exc:  # noqa: BLE001
        raise CVParserError(f"Failed to open PDF '{path}': {exc}") from exc

    try:
        parts: list[str] = []
        for page in doc:
            text = page.get_text()
            if text:
                parts.append(text)
        return "\n".join(parts)
    finally:
        doc.close()


def extract_docx_text(file_path: str | Path) -> str:
    """Extract text from a DOCX file using python-docx.

    Args:
        file_path: Path to the DOCX file.

    Returns:
        Extracted text as a single string. May be empty for blank documents.

    Raises:
        CVParserError: If the file cannot be opened or read.
    """
    path = Path(file_path)
    try:
        doc = Document(str(path))
    except Exception as exc:  # noqa: BLE001
        raise CVParserError(f"Failed to open DOCX '{path}': {exc}") from exc

    try:
        parts: list[str] = []
        for paragraph in doc.paragraphs:
            if paragraph.text:
                parts.append(paragraph.text)
        # Also extract text from tables.
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text:
                        parts.append(cell.text)
        return "\n".join(parts)
    except Exception as exc:  # noqa: BLE001
        raise CVParserError(f"Failed to read DOCX '{path}': {exc}") from exc


def extract_text(file_path: str | Path) -> str:
    """Extract text from a CV file based on its extension.

    Args:
        file_path: Path to the CV file.

    Returns:
        Extracted text as a single string.

    Raises:
        UnsupportedFileExtensionError: If the extension is not supported.
        EmptyDocumentError: If no text could be extracted.
        CVParserError: If the file cannot be read.
    """
    validate_file_extension(file_path)
    path = Path(file_path)

    if not path.exists():
        raise CVParserError(f"File not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        text = extract_pdf_text(path)
    elif suffix == ".docx":
        text = extract_docx_text(path)
    else:  # pragma: no cover - validate_file_extension already guards this
        raise UnsupportedFileExtensionError(f"Unsupported extension: {suffix}")

    if not text or not text.strip():
        raise EmptyDocumentError(
            f"No extractable text found in '{path}'. "
            "The document may be empty or image-based (OCR not supported)."
        )

    return text.strip()