"""Extract bounded plain text locally from a stored PDF or DOCX."""
from pathlib import Path
from zipfile import ZipFile

from core.config import settings


MAX_RESUME_CHARS = 16_000
MAX_PDF_PAGES = 20
MAX_DOCX_EXPANDED_BYTES = 25 * 1024 * 1024


def _bounded_text(parts):
    """Join text fragments and record whether any content exceeded the limit."""
    fragments = []
    remaining = MAX_RESUME_CHARS
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if fragments:
            part = "\n" + part
        fragments.append(part[:remaining])
        remaining -= len(part)
        if remaining < 0:
            return "".join(fragments), False
    return "".join(fragments), True


def _pdf_text(path):
    """Extract a bounded number of pages from the PDF's text layer."""
    import fitz

    with fitz.open(path, filetype="pdf") as document:
        if document.needs_pass:
            return "", False
        pages = min(len(document), MAX_PDF_PAGES)
        pages_fully_readable = True

        def parts():
            nonlocal pages_fully_readable
            for page_number in range(pages):
                page = document[page_number]
                page_text = page.get_text(sort=True)
                pages_fully_readable = (
                    pages_fully_readable
                    and bool(page_text.strip())
                    and not page.get_image_info()
                    and page.first_annot is None
                    and page.first_widget is None
                )
                yield page_text

        text, within_budget = _bounded_text(parts())
        return text, within_budget and pages_fully_readable and pages == len(document)


def _docx_text(path):
    """Read the DOCX body, including table, hyperlink, and text box text."""
    from lxml import etree

    with ZipFile(path) as archive:
        members = archive.infolist()
        if sum(member.file_size for member in members) > MAX_DOCX_EXPANDED_BYTES:
            return "", False
        body = archive.read("word/document.xml")
        root = etree.fromstring(
            body, etree.XMLParser(resolve_entities=False, no_network=True)
        )
        word_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        parts = (
            "".join(node.text or "" for node in paragraph.iter(word_ns + "t")
                    if next(node.iterancestors(word_ns + "p"), None) is paragraph)
            for paragraph in root.iter(word_ns + "p")
        )
        text, within_budget = _bounded_text(parts)
        # Supporting details may appear outside the body or inside images.
        body_only = not any(member.filename.startswith((
            "word/header", "word/footer", "word/media/", "word/footnotes", "word/endnotes"
        )) for member in members)
        return text, within_budget and body_only


def load_resume_text(file_path: str) -> tuple[str, bool]:
    """Return available text and whether extraction stayed within supported bounds."""
    try:
        path = Path(file_path)
        if path.stat().st_size > settings.MAX_UPLOAD_SIZE:
            return "", False
        if path.suffix.lower() == ".pdf":
            return _pdf_text(path)
        if path.suffix.lower() == ".docx":
            return _docx_text(path)
    except Exception:
        # Parser errors may include document content or private filesystem paths.
        return "", False
    return "", False
