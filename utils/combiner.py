"""
Document combiner - combines multiple documents into a single PDF.
"""

import os
from pathlib import Path
from typing import List, Tuple
from io import BytesIO

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_LEFT

from .converters import extract_text, get_supported_extensions


def create_pdf_from_texts(
    texts: List[Tuple[str, str]],
    output_path: str,
    add_separators: bool = True
) -> str:
    """
    Create a PDF from a list of text contents.

    Args:
        texts: List of tuples (filename, text_content)
        output_path: Path to save the output PDF
        add_separators: Whether to add page breaks between documents

    Returns:
        Path to the created PDF
    """
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'DocumentTitle',
        parent=styles['Heading1'],
        fontSize=14,
        spaceAfter=12,
        textColor='#333333'
    )

    body_style = ParagraphStyle(
        'DocumentBody',
        parent=styles['Normal'],
        fontSize=11,
        leading=14,
        alignment=TA_LEFT,
        spaceAfter=6
    )

    story = []

    for i, (filename, text) in enumerate(texts):
        # Add document title
        safe_filename = _escape_xml(filename)
        story.append(Paragraph(f"<b>{safe_filename}</b>", title_style))
        story.append(Spacer(1, 0.2 * inch))

        # Add document content
        paragraphs = text.split('\n')
        for para in paragraphs:
            para = para.strip()
            if para:
                safe_para = _escape_xml(para)
                story.append(Paragraph(safe_para, body_style))
            else:
                story.append(Spacer(1, 0.1 * inch))

        # Add page break between documents (except for the last one)
        if add_separators and i < len(texts) - 1:
            story.append(PageBreak())

    doc.build(story)
    return output_path


def _escape_xml(text: str) -> str:
    """Escape special XML characters for ReportLab."""
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
    return text


def combine_documents(
    file_paths: List[str],
    output_path: str,
    add_separators: bool = True
) -> str:
    """
    Combine multiple documents into a single PDF.

    Args:
        file_paths: List of paths to documents to combine
        output_path: Path to save the combined PDF
        add_separators: Whether to add page breaks between documents

    Returns:
        Path to the combined PDF

    Raises:
        ValueError: If no valid documents are provided
    """
    if not file_paths:
        raise ValueError("No documents provided")

    texts = []
    errors = []

    for file_path in file_paths:
        try:
            text = extract_text(file_path)
            filename = Path(file_path).name
            texts.append((filename, text))
        except Exception as e:
            errors.append(f"{Path(file_path).name}: {str(e)}")

    if not texts:
        raise ValueError(f"No documents could be processed. Errors: {'; '.join(errors)}")

    return create_pdf_from_texts(texts, output_path, add_separators)


def combine_documents_in_memory(
    file_paths: List[str],
    add_separators: bool = True
) -> BytesIO:
    """
    Combine multiple documents into a PDF in memory.

    Args:
        file_paths: List of paths to documents to combine
        add_separators: Whether to add page breaks between documents

    Returns:
        BytesIO object containing the PDF

    Raises:
        ValueError: If no valid documents are provided
    """
    if not file_paths:
        raise ValueError("No documents provided")

    texts = []
    errors = []

    for file_path in file_paths:
        try:
            text = extract_text(file_path)
            filename = Path(file_path).name
            texts.append((filename, text))
        except Exception as e:
            errors.append(f"{Path(file_path).name}: {str(e)}")

    if not texts:
        raise ValueError(f"No documents could be processed. Errors: {'; '.join(errors)}")

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'DocumentTitle',
        parent=styles['Heading1'],
        fontSize=14,
        spaceAfter=12,
        textColor='#333333'
    )

    body_style = ParagraphStyle(
        'DocumentBody',
        parent=styles['Normal'],
        fontSize=11,
        leading=14,
        alignment=TA_LEFT,
        spaceAfter=6
    )

    story = []

    for i, (filename, text) in enumerate(texts):
        safe_filename = _escape_xml(filename)
        story.append(Paragraph(f"<b>{safe_filename}</b>", title_style))
        story.append(Spacer(1, 0.2 * inch))

        paragraphs = text.split('\n')
        for para in paragraphs:
            para = para.strip()
            if para:
                safe_para = _escape_xml(para)
                story.append(Paragraph(safe_para, body_style))
            else:
                story.append(Spacer(1, 0.1 * inch))

        if add_separators and i < len(texts) - 1:
            story.append(PageBreak())

    doc.build(story)
    buffer.seek(0)
    return buffer
