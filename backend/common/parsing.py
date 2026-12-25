"""Extract plain text from uploaded resumes (PDF, DOCX, TXT) using only pure-Python code."""
import html
import io
import re
import zipfile

MAX_TEXT_CHARS = 20000


class ParseError(ValueError):
    pass


def _pdf_text(data):
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ParseError("The PDF is password protected")
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    except ParseError:
        raise
    except Exception as exc:  # corrupt or unsupported PDF
        raise ParseError(f"Could not read the PDF ({type(exc).__name__})") from exc


def _docx_text(data):
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            xml = z.read("word/document.xml").decode("utf-8", errors="replace")
    except (zipfile.BadZipFile, KeyError) as exc:
        raise ParseError("The file is not a valid DOCX document") from exc
    xml = re.sub(r"</w:p>", "\n", xml)
    xml = re.sub(r"<w:tab/>|<w:br/>", " ", xml)
    text = re.sub(r"<[^>]+>", "", xml)
    return html.unescape(text)


def extract_text(data, filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext == "pdf":
        if not data.startswith(b"%PDF-"):
            raise ParseError("The uploaded file is not a valid PDF document")
        text = _pdf_text(data)
    elif ext == "docx":
        if not data.startswith(b"PK"):
            raise ParseError("The uploaded file is not a valid DOCX document")
        text = _docx_text(data)
    elif ext == "txt":
        text = data.decode("utf-8", errors="replace")
    else:
        raise ParseError(f"Unsupported file type: .{ext}")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text).strip()
    if len(text) < 40:
        raise ParseError("No readable text found. Scanned or image-only resumes are not supported.")
    return text[:MAX_TEXT_CHARS]
