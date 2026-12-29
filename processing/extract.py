import io

import pymupdf
import pytesseract
from PIL import Image

GDOC = "application/vnd.google-apps.document"


class Skip(Exception):
    """A file we can't index, with the reason."""


def download(drive, f):
    if f["mimeType"] == GDOC:  # markdown keeps headings and tables
        return drive.files().export_media(
            fileId=f["id"], mimeType="text/markdown").execute()
    return drive.files().get_media(fileId=f["id"]).execute()


def decode(data):
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def pdf_pages(data):
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception:
        raise Skip("corrupt PDF")
    if doc.needs_pass:
        raise Skip("password protected")
    pages = []
    for n, page in enumerate(doc, 1):
        text = page.get_text("text", sort=True).strip()
        if len(text) < 30:  # probably a scan, so use OCR
            png = page.get_pixmap(dpi=300).tobytes("png")
            ocr = pytesseract.image_to_string(Image.open(io.BytesIO(png)))
            text = ocr.strip() or text
        if text:
            pages.append({"page": n, "text": text})
    return pages


def extract(drive, f):
    """Return [{"page": n, "text": ...}] for one Drive file."""
    mime = f["mimeType"]
    if f["name"].startswith("."):
        raise Skip("hidden system file")
    if mime not in (GDOC, "application/pdf", "text/plain"):
        raise Skip("unsupported type")
    data = download(drive, f)
    if mime == "application/pdf":
        pages = pdf_pages(data)
    else:
        pages = [{"page": 1, "text": decode(data).strip()}]
    if not any(p["text"] for p in pages):
        raise Skip("no text")
    return pages