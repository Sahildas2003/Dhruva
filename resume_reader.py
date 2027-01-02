import os
import re
from urllib.parse import urlsplit
from pypdf import PdfReader
from docx import Document
from docx.oxml.ns import qn
from striprtf.striprtf import rtf_to_text
from pathlib import Path

SUPPORTED_TYPES = ["pdf", "docx", "txt", "md", "rtf"]


def document_links(file_path):
    """Read actual hyperlink targets without following external URLs."""
    targets = []
    if file_path.lower().endswith('.pdf'):
        for page in PdfReader(file_path).pages:
            for annotation in page.get('/Annots', []):
                item = annotation.get_object()
                action = item.get('/A')
                if action:
                    action = action.get_object()
                    if action.get('/S') == '/URI':
                        targets.append(str(action.get('/URI', '')))
    elif file_path.lower().endswith('.docx'):
        document = Document(file_path)
        parts = [document.part]
        for section in document.sections:
            parts.extend([section.header.part, section.footer.part])
        for part in parts:
            targets.extend(str(rel.target_ref) for rel in part.rels.values()
                           if rel.is_external and rel.reltype.endswith('/hyperlink'))
    elif file_path.lower().endswith('.rtf'):
        raw = Path(file_path).read_text(encoding='utf-8', errors='ignore')
        targets.extend(re.findall(r'HYPERLINK\s+"([^"\r\n]+)"', raw, re.I))
    links = []
    for target in targets:
        target = target.strip()
        if len(target) > 2048 or re.search(r'[\x00-\x20<>"\\]', target):
            continue
        try:
            parsed = urlsplit(target)
            if parsed.scheme in ('https', 'http') and parsed.hostname and not parsed.username and not parsed.password:
                if target not in links:
                    links.append(target)
        except ValueError:
            continue
    return links[:30]


def read_pdf_text(file_path):
    reader = PdfReader(file_path)

    all_text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            all_text = all_text + page_text + "\n"

    return all_text.strip()


def read_docx_text(file_path):
    document = Document(file_path)

    all_text = ""

    # 1. Header (the top of the page, where people often put name and contact)
    for section in document.sections:
        for paragraph in section.header.paragraphs:
            all_text = all_text + paragraph.text + "\n"

    # 2. Normal paragraphs (the main body)
    for paragraph in document.paragraphs:
        all_text = all_text + paragraph.text + "\n"

    # 3. Tables (many resume templates use tables for layout)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                all_text = all_text + cell.text + "\n"

    return all_text.strip()


def read_text_file(file_path):
    with open(file_path, "r", encoding="utf-8", errors="ignore") as file:
        return file.read().strip()


def read_rtf_file(file_path):
    with open(file_path, "r", encoding="utf-8", errors="ignore") as file:
        rtf_content = file.read()
    return rtf_to_text(rtf_content).strip()


def read_resume(file_path):
    # Check 1: does the file exist?
    if not os.path.exists(file_path):
        return None, "I couldn't find that file. Please check the name."

    name = file_path.lower()

    # Checks 2 and 3: the right type, read with a safety net
    try:
        if name.endswith(".pdf"):
            text = read_pdf_text(file_path)
        elif name.endswith(".docx"):
            text = read_docx_text(file_path)
        elif name.endswith((".txt", ".md")):
            text = read_text_file(file_path)
        elif name.endswith(".rtf"):
            text = read_rtf_file(file_path)
        else:
            return None, "Sorry, I can read these file types: " + ", ".join(SUPPORTED_TYPES) + ". For .doc or .pages files, please Save As / Export to PDF or DOCX."
    except Exception:
        return None, "Sorry, this file looks damaged or isn't really the type its name says. Please export it again from Word or Google Docs (File → Save As / Download)."

    # Check 4: did we find enough words?
    if len(text.split()) < 50:
        return None, "I could only find very little text in this file. If it's a scanned picture, please export your resume again from Word or Google Docs."

    return text, None


def look_at_layout(file_path):
    # Things that confuse the software companies use: tables, side-by-side columns and pictures
    facts = {"type": file_path.rsplit(".", 1)[-1].lower(), "pages": 1, "tables": 0, "pictures": 0, "columns": False, "odd_bullets": ""}
    try:
        if facts["type"] == "docx":
            document = Document(file_path)
            facts["tables"] = len(document.tables)
            facts["pictures"] = len(document.inline_shapes)
            for section in document.sections:
                for columns in section._sectPr.findall(qn("w:cols")):
                    facts["columns"] = facts["columns"] or int(columns.get(qn("w:num"), 1)) > 1
        elif facts["type"] == "pdf":
            reader = PdfReader(file_path)
            facts["pages"] = len(reader.pages)
            facts["pictures"] = sum(len(page.images) for page in reader.pages)
            facts["columns"] = has_columns(reader.pages[0])
            lines = "\n".join(page.extract_text() or "" for page in reader.pages).split("\n")
            if sum(line.strip().startswith("{ ") for line in lines) >= 2:
                facts["odd_bullets"] = "{"        # some fonts show a dot to people but a { to software
    except Exception:
        pass        # the layout is only a hint, so never stop the upload because of it
    return facts


def has_columns(page):
    # Note where each piece of text starts. In a two-column page many long pieces start near the middle
    starts = []

    def note(text, cm, tm, font, size):
        if len(text.strip()) > 12:
            starts.append(tm[4] * cm[0] + cm[4])

    page.extract_text(visitor_text=note)
    width = float(page.mediabox.width)
    left = sum(x < width * 0.25 for x in starts)
    middle = sum(width * 0.33 < x < width * 0.62 for x in starts)
    return len(starts) >= 12 and left >= 5 and middle >= 0.3 * len(starts)


def read_upload(file_path):
    """Return bounded resume text and layout hints for an uploaded file."""
    text, error = read_resume(file_path)
    if error:
        return None, {}, error
    if len(text) > 150_000:
        return None, {}, "This file contains too much text for a resume. Please upload a shorter document."
    facts = look_at_layout(file_path)
    try:
        facts['links'] = document_links(file_path)
    except Exception:
        facts['links'] = []
    # Keep hyperlink targets in the parsed contact header for every downstream
    # consumer, including matching, document export and saved profiles.
    contact_links = []
    for link in facts['links']:
        host = (urlsplit(link).hostname or '').lower()
        if host in ('linkedin.com', 'www.linkedin.com', 'github.com', 'www.github.com') and link not in text:
            contact_links.append(link)
    if contact_links:
        lines = text.splitlines()
        lines.insert(1, ' | '.join(contact_links))
        text = '\n'.join(lines)
    return text, facts, None


if __name__ == "__main__":
    import json
    import resource
    import sys

    # This process only parses one upload and does not need app credentials.
    if len(sys.argv) != 2:
        raise SystemExit(2)
    resource.setrlimit(resource.RLIMIT_AS, (256 * 1024 * 1024, 256 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_CPU, (12, 15))
    print(json.dumps(read_upload(sys.argv[1])))
