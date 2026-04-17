#!/usr/bin/env python3
"""
nb2pdf_agent.py — Jupyter Notebook to PDF AI Agent
Converts any .ipynb file into a professionally formatted PDF report.
"""

import sys
import json
import base64
import re
import argparse
import os
from io import BytesIO
from datetime import datetime

# ReportLab imports
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, Image, KeepTogether, Preformatted
)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Pygments for syntax highlighting
from pygments import highlight
from pygments.lexers import PythonLexer, get_lexer_by_name
from pygments.formatters import HtmlFormatter
from pygments.token import Token

# PIL for image handling
from PIL import Image as PILImage

import mistune


# ─────────────────────────────────────────────
#  COLOUR PALETTE
# ─────────────────────────────────────────────
BRAND_BLUE       = colors.HexColor("#1a56db")
BRAND_DARK       = colors.HexColor("#111827")
BRAND_GRAY       = colors.HexColor("#6b7280")
CODE_BG          = colors.HexColor("#1e1e2e")
CODE_FG          = colors.HexColor("#cdd6f4")
OUTPUT_BG        = colors.HexColor("#f8fafc")
OUTPUT_BORDER    = colors.HexColor("#e2e8f0")
MD_BG            = colors.HexColor("#ffffff")
HEADER_BG        = colors.HexColor("#1a56db")
ACCENT_GREEN     = colors.HexColor("#10b981")
ACCENT_RED       = colors.HexColor("#ef4444")
ACCENT_YELLOW    = colors.HexColor("#f59e0b")
HEADING1_COLOR   = colors.HexColor("#111827")
HEADING2_COLOR   = colors.HexColor("#1e40af")
HEADING3_COLOR   = colors.HexColor("#374151")
TOC_LINK         = colors.HexColor("#1a56db")


# ─────────────────────────────────────────────
#  STYLE DEFINITIONS
# ─────────────────────────────────────────────
def build_styles():
    base = getSampleStyleSheet()

    styles = {
        "Title": ParagraphStyle(
            "Title",
            fontName="Helvetica-Bold",
            fontSize=28,
            textColor=colors.white,
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "Subtitle": ParagraphStyle(
            "Subtitle",
            fontName="Helvetica",
            fontSize=13,
            textColor=colors.HexColor("#bfdbfe"),
            alignment=TA_CENTER,
            spaceAfter=4,
        ),
        "Meta": ParagraphStyle(
            "Meta",
            fontName="Helvetica",
            fontSize=10,
            textColor=colors.HexColor("#93c5fd"),
            alignment=TA_CENTER,
            spaceAfter=2,
        ),
        "H1": ParagraphStyle(
            "H1",
            fontName="Helvetica-Bold",
            fontSize=20,
            textColor=HEADING1_COLOR,
            spaceBefore=18,
            spaceAfter=8,
            borderPad=0,
        ),
        "H2": ParagraphStyle(
            "H2",
            fontName="Helvetica-Bold",
            fontSize=15,
            textColor=HEADING2_COLOR,
            spaceBefore=14,
            spaceAfter=6,
        ),
        "H3": ParagraphStyle(
            "H3",
            fontName="Helvetica-Bold",
            fontSize=12,
            textColor=HEADING3_COLOR,
            spaceBefore=10,
            spaceAfter=4,
        ),
        "H4": ParagraphStyle(
            "H4",
            fontName="Helvetica-BoldOblique",
            fontSize=11,
            textColor=HEADING3_COLOR,
            spaceBefore=8,
            spaceAfter=3,
        ),
        "Body": ParagraphStyle(
            "Body",
            fontName="Helvetica",
            fontSize=10.5,
            textColor=BRAND_DARK,
            leading=16,
            alignment=TA_JUSTIFY,
            spaceAfter=6,
        ),
        "BulletItem": ParagraphStyle(
            "BulletItem",
            fontName="Helvetica",
            fontSize=10.5,
            textColor=BRAND_DARK,
            leading=15,
            leftIndent=20,
            bulletIndent=8,
            spaceAfter=3,
        ),
        "Bold": ParagraphStyle(
            "Bold",
            fontName="Helvetica-Bold",
            fontSize=10.5,
            textColor=BRAND_DARK,
            leading=16,
        ),
        "InlineCode": ParagraphStyle(
            "InlineCode",
            fontName="Courier",
            fontSize=9.5,
            textColor=colors.HexColor("#be185d"),
            leading=14,
        ),
        "CodeLabel": ParagraphStyle(
            "CodeLabel",
            fontName="Helvetica-Bold",
            fontSize=8,
            textColor=colors.HexColor("#94a3b8"),
            leading=10,
        ),
        "OutputLabel": ParagraphStyle(
            "OutputLabel",
            fontName="Helvetica-Bold",
            fontSize=8,
            textColor=ACCENT_GREEN,
            leading=10,
        ),
        "ErrorLabel": ParagraphStyle(
            "ErrorLabel",
            fontName="Helvetica-Bold",
            fontSize=8,
            textColor=ACCENT_RED,
            leading=10,
        ),
        "OutputText": ParagraphStyle(
            "OutputText",
            fontName="Courier",
            fontSize=9,
            textColor=colors.HexColor("#1e293b"),
            leading=13,
        ),
        "ErrorText": ParagraphStyle(
            "ErrorText",
            fontName="Courier",
            fontSize=9,
            textColor=ACCENT_RED,
            leading=13,
        ),
        "TOCEntry1": ParagraphStyle(
            "TOCEntry1",
            fontName="Helvetica-Bold",
            fontSize=11,
            textColor=BRAND_DARK,
            leading=16,
            leftIndent=0,
        ),
        "TOCEntry2": ParagraphStyle(
            "TOCEntry2",
            fontName="Helvetica",
            fontSize=10,
            textColor=BRAND_GRAY,
            leading=14,
            leftIndent=16,
        ),
        "FooterStyle": ParagraphStyle(
            "FooterStyle",
            fontName="Helvetica",
            fontSize=8,
            textColor=colors.HexColor("#94a3b8"),
            alignment=TA_CENTER,
        ),
        "CellNumber": ParagraphStyle(
            "CellNumber",
            fontName="Courier-Bold",
            fontSize=8,
            textColor=BRAND_BLUE,
        ),
    }
    return styles


# ─────────────────────────────────────────────
#  PAGE TEMPLATES (header / footer)
# ─────────────────────────────────────────────
class PageTemplate:
    def __init__(self, notebook_title="Jupyter Notebook Report"):
        self.notebook_title = notebook_title
        self.page_width, self.page_height = A4

    def on_page(self, canvas, doc):
        canvas.saveState()
        w, h = A4

        # ── Header bar ──
        canvas.setFillColor(HEADER_BG)
        canvas.rect(0, h - 1.1*cm, w, 1.1*cm, fill=1, stroke=0)

        # Notebook title in header
        canvas.setFont("Helvetica-Bold", 9)
        canvas.setFillColor(colors.white)
        title_str = self.notebook_title[:70] + ("…" if len(self.notebook_title) > 70 else "")
        canvas.drawString(1.5*cm, h - 0.72*cm, title_str)

        # Right side: page indicator
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#bfdbfe"))
        page_text = f"Page {doc.page}"
        canvas.drawRightString(w - 1.5*cm, h - 0.72*cm, page_text)

        # ── Footer bar ──
        canvas.setStrokeColor(colors.HexColor("#e2e8f0"))
        canvas.setLineWidth(0.5)
        canvas.line(1.5*cm, 1.0*cm, w - 1.5*cm, 1.0*cm)

        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#94a3b8"))
        canvas.drawString(1.5*cm, 0.65*cm, "Generated by nb2pdf_agent · Jupyter Notebook AI Report")
        canvas.drawRightString(w - 1.5*cm, 0.65*cm, datetime.now().strftime("%Y-%m-%d %H:%M"))

        canvas.restoreState()

    def on_first_page(self, canvas, doc):
        # No header/footer on cover page
        pass


# ─────────────────────────────────────────────
#  SYNTAX HIGHLIGHTER  (Pygments → ReportLab)
# ─────────────────────────────────────────────
PYGMENTS_DARK = {
    Token.Keyword:           "#ff79c6",
    Token.Keyword.Namespace: "#ff79c6",
    Token.Name.Builtin:      "#8be9fd",
    Token.Name.Function:     "#50fa7b",
    Token.Name.Class:        "#50fa7b",
    Token.Name.Decorator:    "#ffb86c",
    Token.String:            "#f1fa8c",
    Token.String.Doc:        "#f1fa8c",
    Token.Number:            "#bd93f9",
    Token.Comment:           "#6272a4",
    Token.Comment.Single:    "#6272a4",
    Token.Operator:          "#ff79c6",
    Token.Punctuation:       "#f8f8f2",
    Token.Name:              "#f8f8f2",
    Token.Text:              "#f8f8f2",
    Token.Error:             "#ff5555",
}

def _esc(text):
    """Escape XML special chars for ReportLab Paragraph."""
    return (text
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;"))


def tokenize_python(code):
    """Returns list of (color_hex, text) tuples."""
    from pygments.lexers import PythonLexer
    from pygments import lex

    lexer = PythonLexer()
    result = []
    for ttype, value in lex(code, lexer):
        color = None
        for token_type, col in PYGMENTS_DARK.items():
            if ttype is token_type or ttype in token_type:
                color = col
                break
        if color is None:
            color = "#f8f8f2"
        result.append((color, value))
    return result


def code_to_paragraph_lines(code, styles):
    """Convert Python code into a list of Paragraphs with syntax highlighting."""
    lines = code.split("\n")
    # Remove trailing empty lines
    while lines and not lines[-1].strip():
        lines.pop()

    # Tokenize the full code block
    tokens = tokenize_python(code)

    # Rebuild line-by-line colored spans
    # We'll flatten tokens back to lines
    full_colored = ""
    for color, value in tokens:
        escaped = _esc(value)
        escaped = escaped.replace("\n", '<br/>')
        full_colored += f'<font color="{color}">{escaped}</font>'

    # Wrap in a styled paragraph
    code_style = ParagraphStyle(
        "CodeContent",
        fontName="Courier",
        fontSize=8.5,
        textColor=CODE_FG,
        leading=13,
        leftIndent=0,
        rightIndent=0,
        backColor=CODE_BG,
    )
    return [Paragraph(full_colored, code_style)]


# ─────────────────────────────────────────────
#  MARKDOWN PARSER
# ─────────────────────────────────────────────
def parse_markdown(md_text, styles):
    """Convert markdown text to a list of ReportLab flowables."""
    flowables = []
    lines = md_text.split("\n")
    i = 0
    buffer = []

    def flush_buffer():
        nonlocal buffer
        if buffer:
            text = " ".join(buffer).strip()
            if text:
                text = apply_inline(text)
                flowables.append(Paragraph(text, styles["Body"]))
            buffer = []

    def apply_inline(text):
        """Handle bold, italic, inline code, links."""
        # Bold+italic
        text = re.sub(r'\*\*\*(.*?)\*\*\*', r'<b><i>\1</i></b>', text)
        # Bold
        text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
        text = re.sub(r'__(.*?)__', r'<b>\1</b>', text)
        # Italic
        text = re.sub(r'\*(.*?)\*', r'<i>\1</i>', text)
        text = re.sub(r'_(.*?)_', r'<i>\1</i>', text)
        # Inline code
        text = re.sub(r'`([^`]+)`', lambda m:
            f'<font name="Courier" color="#be185d">{_esc(m.group(1))}</font>', text)
        # Links
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'<u>\1</u>', text)
        # Strikethrough
        text = re.sub(r'~~(.*?)~~', r'<strike>\1</strike>', text)
        return text

    while i < len(lines):
        line = lines[i]

        # Headings
        h_match = re.match(r'^(#{1,4})\s+(.*)', line)
        if h_match:
            flush_buffer()
            level = len(h_match.group(1))
            text = apply_inline(h_match.group(2).strip())
            style_key = f"H{level}" if level <= 4 else "H4"
            flowables.append(Spacer(1, 4))
            flowables.append(Paragraph(text, styles[style_key]))
            if level == 1:
                flowables.append(HRFlowable(width="100%", thickness=1.5,
                                            color=BRAND_BLUE, spaceAfter=4))
            elif level == 2:
                flowables.append(HRFlowable(width="100%", thickness=0.5,
                                            color=colors.HexColor("#e5e7eb"), spaceAfter=2))
            i += 1
            continue

        # Horizontal rule
        if re.match(r'^(---+|===+|\*\*\*+)$', line.strip()):
            flush_buffer()
            flowables.append(HRFlowable(width="100%", thickness=0.8,
                                        color=BRAND_GRAY, spaceBefore=4, spaceAfter=4))
            i += 1
            continue

        # Fenced code blocks in markdown
        if line.startswith("```"):
            flush_buffer()
            lang = line[3:].strip() or "text"
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # skip closing ```
            code_text = "\n".join(code_lines)

            # Render as a dark code block
            inner_paras = code_to_paragraph_lines(code_text, styles) if lang == "python" else [
                Paragraph(_esc(code_text).replace("\n", "<br/>"),
                          ParagraphStyle("MCB", fontName="Courier", fontSize=8.5,
                                         textColor=CODE_FG, leading=13))
            ]
            code_table = Table(
                [[inner_paras[0] if inner_paras else Paragraph("", styles["Body"])]],
                colWidths=[15.5*cm]
            )
            code_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
                ("ROUNDEDCORNERS", [6]),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#313244")),
            ]))
            flowables.append(Spacer(1, 4))
            flowables.append(code_table)
            flowables.append(Spacer(1, 4))
            continue

        # Unordered list
        ul_match = re.match(r'^(\s*)[-*+]\s+(.*)', line)
        if ul_match:
            flush_buffer()
            indent = len(ul_match.group(1))
            text = apply_inline(ul_match.group(2).strip())
            bullet_style = ParagraphStyle(
                "Bullet",
                parent=styles["BulletItem"],
                leftIndent=20 + indent * 8,
                bulletIndent=8 + indent * 8,
            )
            flowables.append(Paragraph(f"• {text}", bullet_style))
            i += 1
            continue

        # Ordered list
        ol_match = re.match(r'^(\s*)\d+\.\s+(.*)', line)
        if ol_match:
            flush_buffer()
            text = apply_inline(ol_match.group(2).strip())
            flowables.append(Paragraph(f"◦ {text}", styles["BulletItem"]))
            i += 1
            continue

        # Blockquote
        bq_match = re.match(r'^>\s*(.*)', line)
        if bq_match:
            flush_buffer()
            text = apply_inline(bq_match.group(1))
            bq_style = ParagraphStyle(
                "Blockquote",
                fontName="Helvetica-Oblique",
                fontSize=10,
                textColor=BRAND_GRAY,
                leftIndent=20,
                leading=15,
                borderPad=6,
                borderColor=BRAND_BLUE,
                borderWidth=2,
                borderRadius=2,
            )
            flowables.append(Paragraph(text, bq_style))
            i += 1
            continue

        # Empty line
        if not line.strip():
            flush_buffer()
            flowables.append(Spacer(1, 4))
            i += 1
            continue

        # Regular text
        buffer.append(_esc(line))
        i += 1

    flush_buffer()
    return flowables


# ─────────────────────────────────────────────
#  OUTPUT RENDERER
# ─────────────────────────────────────────────
def render_output(output, styles, cell_idx):
    """Convert a cell output dict to flowables."""
    flowables = []
    output_type = output.get("output_type", "")

    def output_box(content_flowables, is_error=False):
        bg = colors.HexColor("#fff5f5") if is_error else OUTPUT_BG
        border = ACCENT_RED if is_error else OUTPUT_BORDER
        inner = [[f] for f in content_flowables]
        if not inner:
            return []

        # Flatten to single table cell
        combined = []
        for row in inner:
            combined.extend(row)

        t = Table([[combined[0] if combined else Paragraph("", styles["Body"])]],
                  colWidths=[15.5*cm])
        if len(combined) > 1:
            # Multiple flowables: put them in a nested table
            rows = [[f] for f in combined]
            t = Table(rows, colWidths=[15.5*cm])

        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), bg),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("BOX", (0, 0), (-1, -1), 0.8, border),
            ("LINEBELOW", (0, 0), (-1, 0), 0.5, border),
        ]))
        return [t]

    # ── stream / display_data / execute_result ──
    if output_type in ("stream", "display_data", "execute_result"):
        is_error = output_type == "stream" and output.get("name") == "stderr"

        # Text output
        text = ""
        if "text" in output:
            raw = output["text"]
            text = "".join(raw) if isinstance(raw, list) else raw

        # MIME data
        data = output.get("data", {})
        plain = data.get("text/plain", "")
        if isinstance(plain, list):
            plain = "".join(plain)
        html_data = data.get("text/html", "")

        combined_text = text or plain

        result = []
        label = "stderr" if is_error else ("Out" if output_type == "execute_result" else "stdout")
        label_style = styles["ErrorLabel"] if is_error else styles["OutputLabel"]
        result.append(Paragraph(f"[{label}]", label_style))

        if combined_text:
            # Truncate very long outputs
            lines = combined_text.split("\n")
            if len(lines) > 80:
                combined_text = "\n".join(lines[:80]) + f"\n... [{len(lines)-80} more lines truncated]"

            text_style = styles["ErrorText"] if is_error else styles["OutputText"]
            para = Paragraph(_esc(combined_text).replace("\n", "<br/>"), text_style)
            result.append(para)

        # Image output
        if "image/png" in data:
            try:
                img_data = base64.b64decode(data["image/png"])
                img_buf = BytesIO(img_data)
                pil_img = PILImage.open(img_buf)
                w, h = pil_img.size

                max_w = 14 * cm
                max_h = 10 * cm
                scale = min(max_w / w, max_h / h, 1.0)
                img_buf.seek(0)
                img = Image(img_buf, width=w*scale, height=h*scale)
                result.append(Spacer(1, 4))
                result.append(img)
            except Exception as e:
                result.append(Paragraph(f"[Image render error: {e}]", styles["ErrorText"]))

        if len(result) > 1:
            flowables.extend(output_box(result, is_error))

    # ── error / traceback ──
    elif output_type == "error":
        ename = output.get("ename", "Error")
        evalue = output.get("evalue", "")
        traceback = output.get("traceback", [])

        # Strip ANSI codes
        ansi_escape = re.compile(r'\x1b\[[0-9;]*m')

        result = [Paragraph(f"[ERROR] {ename}: {_esc(evalue)}", styles["ErrorLabel"])]
        tb_clean = [ansi_escape.sub("", line) for line in traceback]
        if tb_clean:
            tb_text = "\n".join(tb_clean[-20:])  # last 20 lines of traceback
            result.append(Paragraph(_esc(tb_text).replace("\n", "<br/>"), styles["ErrorText"]))

        flowables.extend(output_box(result, is_error=True))

    return flowables


# ─────────────────────────────────────────────
#  COVER PAGE
# ─────────────────────────────────────────────
def build_cover(notebook_name, kernel_name, cell_counts, styles):
    w, h = A4
    flowables = []

    # Blue hero banner (simulated with a colored table)
    title_text = notebook_name.replace("_", " ").replace("-", " ").title()
    title_para = Paragraph(title_text, styles["Title"])
    subtitle_para = Paragraph("Jupyter Notebook Report", styles["Subtitle"])

    now = datetime.now().strftime("%B %d, %Y · %H:%M")
    meta_para = Paragraph(f"Generated on {now}", styles["Meta"])

    kernel_para = Paragraph(f"Kernel: {kernel_name}", styles["Meta"])

    stats_data = [
        [
            Paragraph(f"<b>{cell_counts['markdown']}</b>", ParagraphStyle("SC",
                fontName="Helvetica-Bold", fontSize=24, textColor=colors.white,
                alignment=TA_CENTER)),
            Paragraph(f"<b>{cell_counts['code']}</b>", ParagraphStyle("SC",
                fontName="Helvetica-Bold", fontSize=24, textColor=colors.white,
                alignment=TA_CENTER)),
            Paragraph(f"<b>{cell_counts['outputs']}</b>", ParagraphStyle("SC",
                fontName="Helvetica-Bold", fontSize=24, textColor=colors.white,
                alignment=TA_CENTER)),
        ],
        [
            Paragraph("Markdown Cells", ParagraphStyle("SL", fontName="Helvetica",
                fontSize=9, textColor=colors.HexColor("#bfdbfe"), alignment=TA_CENTER)),
            Paragraph("Code Cells", ParagraphStyle("SL", fontName="Helvetica",
                fontSize=9, textColor=colors.HexColor("#bfdbfe"), alignment=TA_CENTER)),
            Paragraph("Outputs", ParagraphStyle("SL", fontName="Helvetica",
                fontSize=9, textColor=colors.HexColor("#bfdbfe"), alignment=TA_CENTER)),
        ],
    ]

    stats_table = Table(stats_data, colWidths=[5*cm, 5*cm, 5*cm])
    stats_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#1e40af")),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEAFTER", (0, 0), (1, -1), 0.5, colors.HexColor("#3b82f6")),
    ]))

    # Hero block
    hero_content = [
        [Paragraph("", styles["Body"])],
        [Spacer(1, 1*cm)],
        [title_para],
        [Spacer(1, 0.2*cm)],
        [subtitle_para],
        [Spacer(1, 0.3*cm)],
        [meta_para],
        [kernel_para],
        [Spacer(1, 1*cm)],
        [stats_table],
        [Spacer(1, 1.5*cm)],
    ]

    hero = Table(hero_content, colWidths=[17*cm])
    hero.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), BRAND_BLUE),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING", (0, 0), (-1, -1), 20),
        ("RIGHTPADDING", (0, 0), (-1, -1), 20),
    ]))

    flowables.append(hero)
    flowables.append(Spacer(1, 1*cm))

    # Decorative accent line
    flowables.append(HRFlowable(width="30%", thickness=3, color=ACCENT_GREEN,
                                 lineCap="round", spaceAfter=0.5*cm))

    # Description block
    desc_style = ParagraphStyle("Desc", fontName="Helvetica", fontSize=11,
                                 textColor=BRAND_GRAY, alignment=TA_CENTER, leading=18)
    flowables.append(Paragraph(
        "This report was automatically generated from a Jupyter Notebook file. "
        "It includes all markdown commentary, source code with syntax highlighting, "
        "and cell outputs in a clean, ready-to-submit format.",
        desc_style
    ))

    flowables.append(PageBreak())
    return flowables


# ─────────────────────────────────────────────
#  TABLE OF CONTENTS
# ─────────────────────────────────────────────
def build_toc_page(toc_entries, styles):
    """Build a manual TOC page from collected headings."""
    flowables = []
    flowables.append(Paragraph("Table of Contents", styles["H1"]))
    flowables.append(HRFlowable(width="100%", thickness=1.5, color=BRAND_BLUE, spaceAfter=12))
    flowables.append(Spacer(1, 0.3*cm))

    for level, text, page_hint in toc_entries:
        style_key = "TOCEntry1" if level == 1 else "TOCEntry2"
        indent = (level - 1) * 16
        dot_style = ParagraphStyle(
            f"TOC{level}",
            fontName="Helvetica-Bold" if level == 1 else "Helvetica",
            fontSize=11 if level == 1 else 10,
            textColor=BRAND_DARK if level == 1 else BRAND_GRAY,
            leading=16,
            leftIndent=indent,
        )
        clean_text = re.sub(r'<[^>]+>', '', text)
        flowables.append(Paragraph(f"{'─ ' if level > 1 else ''}{clean_text}", dot_style))
        flowables.append(Spacer(1, 2))

    flowables.append(PageBreak())
    return flowables


# ─────────────────────────────────────────────
#  CELL RENDERER
# ─────────────────────────────────────────────
def render_cell(cell, cell_idx, styles, toc_entries):
    """Render a single notebook cell to flowables."""
    flowables = []
    cell_type = cell.get("cell_type", "")
    source = cell.get("source", "")
    if isinstance(source, list):
        source = "".join(source)

    # ── Markdown cell ──
    if cell_type == "markdown":
        if not source.strip():
            return []

        # Extract headings for TOC
        for line in source.split("\n"):
            h = re.match(r'^(#{1,3})\s+(.*)', line)
            if h:
                level = len(h.group(1))
                heading_text = h.group(2).strip()
                toc_entries.append((level, heading_text, 0))

        md_flowables = parse_markdown(source, styles)
        flowables.extend(md_flowables)
        flowables.append(Spacer(1, 6))

    # ── Code cell ──
    elif cell_type == "code":
        if not source.strip():
            return []

        # Cell number badge
        exec_count = cell.get("execution_count") or ""
        badge_text = f"In [{exec_count}]:" if exec_count else "In [ ]:"

        badge = Paragraph(badge_text, styles["CellNumber"])

        # Syntax-highlighted code
        code_paras = code_to_paragraph_lines(source, styles)
        code_content = code_paras[0] if code_paras else Paragraph("", styles["Body"])

        code_table = Table(
            [[badge], [code_content]],
            colWidths=[15.5*cm]
        )
        code_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
            ("TOPPADDING", (0, 0), (0, 0), 6),
            ("BOTTOMPADDING", (0, 0), (0, 0), 2),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 1), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 8),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#313244")),
            ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.HexColor("#45475a")),
        ]))

        flowables.append(code_table)

        # Render outputs
        outputs = cell.get("outputs", [])
        for out in outputs:
            out_flowables = render_output(out, styles, cell_idx)
            if out_flowables:
                flowables.append(Spacer(1, 2))
                flowables.extend(out_flowables)

        flowables.append(Spacer(1, 10))

    # ── Raw cell ──
    elif cell_type == "raw":
        if source.strip():
            raw_style = ParagraphStyle("Raw", fontName="Courier", fontSize=9,
                                       textColor=BRAND_GRAY, leading=13,
                                       backColor=colors.HexColor("#f1f5f9"))
            flowables.append(Paragraph(_esc(source).replace("\n", "<br/>"), raw_style))
            flowables.append(Spacer(1, 6))

    return flowables


# ─────────────────────────────────────────────
#  MAIN AGENT
# ─────────────────────────────────────────────
class NotebookToPDFAgent:
    def __init__(self, nb_path: str, output_path: str = None):
        self.nb_path = nb_path
        self.nb_name = os.path.splitext(os.path.basename(nb_path))[0]
        self.output_path = output_path or f"{self.nb_name}_report.pdf"
        self.styles = build_styles()
        self.toc_entries = []

    def load_notebook(self):
        with open(self.nb_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def count_cells(self, cells):
        md = sum(1 for c in cells if c.get("cell_type") == "markdown")
        code = sum(1 for c in cells if c.get("cell_type") == "code")
        outputs = sum(len(c.get("outputs", [])) for c in cells if c.get("cell_type") == "code")
        return {"markdown": md, "code": code, "outputs": outputs}

    def generate(self):
        print(f"[nb2pdf] Loading: {self.nb_path}")
        nb = self.load_notebook()

        cells = nb.get("cells", [])
        kernel_info = nb.get("metadata", {}).get("kernelspec", {})
        kernel_name = kernel_info.get("display_name", "Python")
        cell_counts = self.count_cells(cells)

        print(f"[nb2pdf] Found {len(cells)} cells "
              f"({cell_counts['markdown']} markdown, {cell_counts['code']} code, "
              f"{cell_counts['outputs']} outputs)")

        # Page template
        pt = PageTemplate(self.nb_name)

        # Document
        doc = SimpleDocTemplate(
            self.output_path,
            pagesize=A4,
            leftMargin=2*cm,
            rightMargin=2*cm,
            topMargin=1.8*cm,
            bottomMargin=1.8*cm,
            title=f"{self.nb_name} — Notebook Report",
            author="nb2pdf_agent",
            subject="Jupyter Notebook PDF Export",
        )

        story = []

        # ── Cover page ──
        print("[nb2pdf] Building cover page...")
        story.extend(build_cover(self.nb_name, kernel_name, cell_counts, self.styles))

        # ── First pass: collect TOC entries ──
        toc_entries = []
        cell_flowables_list = []
        for idx, cell in enumerate(cells):
            cell_flow = render_cell(cell, idx, self.styles, toc_entries)
            cell_flowables_list.append(cell_flow)

        # ── TOC page ──
        if toc_entries:
            print(f"[nb2pdf] Building TOC ({len(toc_entries)} entries)...")
            story.extend(build_toc_page(toc_entries, self.styles))

        # ── Section divider ──
        story.append(Paragraph("Notebook Content", self.styles["H1"]))
        story.append(HRFlowable(width="100%", thickness=1.5, color=BRAND_BLUE, spaceAfter=10))
        story.append(Spacer(1, 0.3*cm))

        # ── Cell content ──
        print("[nb2pdf] Rendering cells...")
        for idx, cell_flow in enumerate(cell_flowables_list):
            if cell_flow:
                story.extend(cell_flow)

        # ── Build PDF ──
        print(f"[nb2pdf] Writing PDF: {self.output_path}")
        doc.build(
            story,
            onFirstPage=pt.on_first_page,
            onLaterPages=pt.on_page,
        )
        print(f"[nb2pdf] ✓ Done! PDF saved to: {self.output_path}")
        return self.output_path


# ─────────────────────────────────────────────
#  CLI ENTRY POINT
# ─────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="nb2pdf_agent — Convert Jupyter Notebooks to professional PDFs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python nb2pdf_agent.py notebook.ipynb
  python nb2pdf_agent.py notebook.ipynb -o my_report.pdf
  python nb2pdf_agent.py analysis.ipynb --output reports/analysis_report.pdf
        """
    )
    parser.add_argument("notebook", help="Path to the .ipynb file")
    parser.add_argument("-o", "--output", help="Output PDF path (default: <notebook_name>_report.pdf)")

    args = parser.parse_args()

    if not os.path.exists(args.notebook):
        print(f"[ERROR] File not found: {args.notebook}", file=sys.stderr)
        sys.exit(1)

    if not args.notebook.endswith(".ipynb"):
        print(f"[WARNING] File does not have .ipynb extension: {args.notebook}")

    agent = NotebookToPDFAgent(args.notebook, args.output)
    output_path = agent.generate()
    print(f"\n✅ Report generated: {output_path}")


if __name__ == "__main__":
    main()
