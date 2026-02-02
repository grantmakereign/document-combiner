"""
Document converters for extracting text from various file formats.
"""

import os
import re
from pathlib import Path
from typing import Optional

import markdown
from pypdf import PdfReader
from docx import Document


def extract_text_from_txt(file_path: str) -> str:
    """Extract text from a plain text file."""
    encodings = ['utf-8', 'latin-1', 'cp1252', 'ascii']

    for encoding in encodings:
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                return f.read()
        except UnicodeDecodeError:
            continue

    # Fallback: read as binary and decode with errors ignored
    with open(file_path, 'rb') as f:
        return f.read().decode('utf-8', errors='ignore')


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from a PDF file."""
    try:
        reader = PdfReader(file_path)
        text_parts = []

        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)

        return '\n\n'.join(text_parts)
    except Exception as e:
        raise ValueError(f"Failed to extract text from PDF: {e}")


def extract_text_from_markdown(file_path: str) -> str:
    """Extract text from a Markdown file (returns raw markdown)."""
    return extract_text_from_txt(file_path)


def markdown_to_html(text: str) -> str:
    """Convert markdown text to HTML."""
    return markdown.markdown(text, extensions=['tables', 'fenced_code'])


def extract_text_from_docx(file_path: str) -> str:
    """Extract text from a Word document (.docx)."""
    try:
        doc = Document(file_path)
        paragraphs = []

        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)

        return '\n\n'.join(paragraphs)
    except Exception as e:
        raise ValueError(f"Failed to extract text from DOCX: {e}")


def extract_text_from_html(file_path: str) -> str:
    """Extract text from an HTML file (strips tags)."""
    html_content = extract_text_from_txt(file_path)

    # Remove script and style elements
    html_content = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
    html_content = re.sub(r'<style[^>]*>.*?</style>', '', html_content, flags=re.DOTALL | re.IGNORECASE)

    # Remove HTML tags
    text = re.sub(r'<[^>]+>', ' ', html_content)

    # Clean up whitespace
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()

    return text


def get_converter(file_extension: str):
    """Get the appropriate converter function for a file extension."""
    converters = {
        '.txt': extract_text_from_txt,
        '.pdf': extract_text_from_pdf,
        '.md': extract_text_from_markdown,
        '.markdown': extract_text_from_markdown,
        '.docx': extract_text_from_docx,
        '.html': extract_text_from_html,
        '.htm': extract_text_from_html,
    }

    return converters.get(file_extension.lower())


def extract_text(file_path: str) -> str:
    """
    Extract text from a file based on its extension.

    Args:
        file_path: Path to the file

    Returns:
        Extracted text content

    Raises:
        ValueError: If the file type is not supported
    """
    ext = Path(file_path).suffix.lower()
    converter = get_converter(ext)

    if converter is None:
        raise ValueError(f"Unsupported file type: {ext}")

    return converter(file_path)


def get_supported_extensions() -> list:
    """Return a list of supported file extensions."""
    return ['.txt', '.pdf', '.md', '.markdown', '.docx', '.html', '.htm']
