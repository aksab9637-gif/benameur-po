"""
وحدة التصدير الاحترافي إلى Word (.docx) والملفات النصية
تدعم اتجاه الكتابة من اليمين إلى اليسار (RTL للعربية) ومن اليسار إلى اليمين (LTR للفرنسية).
"""

import re
from typing import List

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


PLACEHOLDER_PATTERN = re.compile(r"\{\{([^{}]+)\}\}")


def extract_placeholders(content: str) -> List[str]:
    """استخراج جميع الحقول القابلة للملء مثل {{الاسم_واللقب}} بدون تكرار وبالترتيب."""
    seen = set()
    ordered: List[str] = []
    for match in PLACEHOLDER_PATTERN.findall(content):
        key = match.strip()
        if key and key not in seen:
            seen.add(key)
            ordered.append(key)
    return ordered


def fill_placeholders(content: str, values: dict) -> str:
    """تعويض الحقول في النص بالقيم التي أدخلها الكاتب العمومي."""
    result = content
    for key, val in values.items():
        if val is not None and str(val).strip() != "":
            result = result.replace(f"{{{{{key}}}}}", str(val).strip())
    return result


def _set_paragraph_rtl(paragraph, is_rtl: bool) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    bidi = OxmlElement("w:bidi")
    bidi.set(qn("w:val"), "1" if is_rtl else "0")
    pPr.append(bidi)


def export_to_docx(
    output_path: str,
    content: str,
    title: str = "",
    direction: str = "rtl",
    office_header: str = "",
) -> str:
    """تصدير الوثيقة المحررة إلى ملف Word (.docx) منسق وجاهز للطباعة."""
    doc = Document()

    # هوامش صفحة A4 قياسية للمحررات الإدارية والقضائية
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.2)

    is_rtl = direction.lower() == "rtl"
    font_name = "Traditional Arabic" if is_rtl else "Calibri"
    font_size = 15 if is_rtl else 11.5

    if office_header.strip():
        hdr_p = doc.add_paragraph()
        hdr_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _set_paragraph_rtl(hdr_p, is_rtl)
        r = hdr_p.add_run(office_header.strip())
        r.bold = True
        r.font.name = font_name
        r.font.size = Pt(11 if not is_rtl else 13)

    for line in content.splitlines():
        p = doc.add_paragraph()
        _set_paragraph_rtl(p, is_rtl)
        stripped = line.strip()

        if stripped.startswith("===") or stripped.startswith("---"):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif title and stripped == title.strip():
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if is_rtl else WD_ALIGN_PARAGRAPH.LEFT

        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.2

        run = p.add_run(line)
        run.font.name = font_name
        run.font.size = Pt(font_size)
        if any(
            stripped.startswith(prefix)
            for prefix in (
                "الجمهورية الجزائرية",
                "عقد ",
                "عريضة ",
                "مذكرة ",
                "الموضوع:",
                "المادة ",
                "فاتورة ",
                "FACTURE",
                "ATTESTATION",
                "Objet :",
            )
        ):
            run.bold = True

    doc.save(output_path)
    return output_path
