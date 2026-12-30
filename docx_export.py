import io
import re
from docx import Document
from docx.shared import Pt


def is_heading(line):
    letters = re.sub(r"[^A-Za-z]", "", line)
    return len(letters) > 0 and line == line.upper() and len(line) < 40


def resume_to_docx_bytes(resume_text):
    document = Document()
    style = document.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    first_line = True
    for line in resume_text.split("\n"):
        line = line.strip().replace("**", "")
        if line == "":
            continue

        if first_line:
            document.add_heading(line, level=0)
            first_line = False
        elif is_heading(line):
            document.add_heading(line, level=2)
        elif line.startswith("- ") or line.startswith("• "):
            document.add_paragraph(line[2:], style="List Bullet")
        else:
            document.add_paragraph(line)

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def safe_filename(company, title, kind="Resume"):
    name = f"{kind}_{company}_{title}"
    name = re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_")
    return name[:80] + ".docx"


def letter_to_docx_bytes(letter):
    # A cover letter has no headings: just clean paragraphs
    document = Document()
    document.styles["Normal"].font.name = "Calibri"
    document.styles["Normal"].font.size = Pt(11)
    for part in letter.split("\n"):
        if part.strip():
            document.add_paragraph(part.strip())
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
