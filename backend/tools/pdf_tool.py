"""
PDF Tool — generate laporan PDF dari konten Markdown.
Text di-sanitize ke latin-1 untuk kompatibilitas fpdf2 built-in fonts.
"""
import os
import re
from datetime import datetime
from fpdf import FPDF


def _safe(text: str) -> str:
    """Encode ke latin-1, ganti karakter yang tidak supported."""
    replacements = {
        "\u2014": "-", "\u2013": "-", "\u2019": "'", "\u2018": "'",
        "\u201c": '"', "\u201d": '"', "\u2022": "*", "\u2026": "...",
        "\u00e9": "e", "\u00e8": "e", "\u00ea": "e", "\u00eb": "e",
        "\u00e0": "a", "\u00e2": "a", "\u00e4": "a", "\u00e5": "a",
        "\u00f4": "o", "\u00f6": "o", "\u00fc": "u", "\u00fb": "u",
        "\u00e7": "c", "\u00f1": "n",
    }
    for ch, rep in replacements.items():
        text = text.replace(ch, rep)
    return text.encode("latin-1", errors="replace").decode("latin-1")


class _ReportPDF(FPDF):
    def __init__(self, title: str):
        super().__init__()
        self.report_title = title
        self.set_auto_page_break(auto=True, margin=15)

    def header(self):
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(50, 50, 50)
        self.cell(0, 8, "PT GEMILANG SATRIA PERKASA - INTELLIGENCE REPORT", align="C")
        self.ln(4)
        self.set_draw_color(200, 200, 200)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"Halaman {self.page_no()} | Confidential | {datetime.now().strftime('%Y-%m-%d')}", align="C")


def _strip_md(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*(.+?)\*",     r"\1", text)
    text = re.sub(r"`(.+?)`",       r"\1", text)
    text = re.sub(r"#{1,6}\s+",     "",    text)
    text = re.sub(r"^\s*[-*+]\s+",  "  * ", text, flags=re.MULTILINE)
    text = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", text)
    return text


def generate_report_pdf(
    sections: dict[str, str],
    output_path: str,
    title: str = "Vendor Intelligence Report",
) -> str:
    """
    Generate PDF laporan dari beberapa seksi konten.
    Args:
        sections: dict {"Judul Seksi": "konten markdown..."}
        output_path: path output file PDF
        title: judul utama laporan
    Returns:
        path file PDF yang dihasilkan
    """
    pdf = _ReportPDF(title)
    pdf.add_page()

    # Cover page
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(20, 60, 120)
    pdf.ln(15)
    pdf.multi_cell(0, 12, _safe(title), align="C")
    pdf.ln(5)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(80, 80, 80)
    pdf.multi_cell(0, 7, f"Dihasilkan: {datetime.now().strftime('%d %B %Y, %H:%M WIB')}", align="C")
    pdf.multi_cell(0, 7, "PT Gemilang Satria Perkasa - Confidential", align="C")
    pdf.ln(10)
    pdf.set_draw_color(20, 60, 120)
    pdf.set_line_width(0.8)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())

    for section_title, content in sections.items():
        if not content or not str(content).strip():
            continue

        pdf.add_page()

        pdf.set_font("Helvetica", "B", 14)
        pdf.set_text_color(20, 60, 120)
        pdf.set_fill_color(230, 240, 255)
        pdf.cell(0, 10, _safe(section_title).upper(), fill=True, ln=True)
        pdf.ln(4)

        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(30, 30, 30)

        text = _safe(_strip_md(str(content)))
        for line in text.split("\n"):
            line = line.rstrip()
            if not line:
                pdf.ln(3)
                continue
            if line.startswith("  *"):
                pdf.set_x(15)
                pdf.multi_cell(0, 6, line.strip())
            else:
                pdf.multi_cell(0, 6, line)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    pdf.output(output_path)
    return output_path
