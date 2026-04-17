# nb2pdf_agent 📓→📄

> **An AI-powered agent that converts any Jupyter Notebook (`.ipynb`) into a professionally formatted PDF report — automatically.**

---

## Features

| Feature | Details |
|---|---|
| **Markdown rendering** | Headings (H1–H4), bold/italic, lists, blockquotes, inline code, fenced code blocks |
| **Syntax highlighting** | Python code cells rendered with a Dracula-inspired dark theme |
| **Output blocks** | `stdout`, `stderr`, `execute_result`, `display_data`, images, error tracebacks |
| **Cover page** | Title, kernel info, cell count statistics |
| **Table of Contents** | Auto-generated from all `#`/`##`/`###` headings in markdown cells |
| **Header & footer** | Notebook title in header, page number, generation timestamp in footer |
| **Professional layout** | A4, 2 cm margins, consistent typography, coloured section dividers |

---

## Requirements

```
Python 3.8+
reportlab>=4.0
pygments>=2.15
mistune>=3.0
Pillow>=10.0
```

Install all dependencies:

```bash
pip install reportlab pygments mistune Pillow
```

---

## Usage

### Basic

```bash
python nb2pdf_agent.py notebook.ipynb
```

Generates `notebook_report.pdf` in the current directory.

### Custom output path

```bash
python nb2pdf_agent.py notebook.ipynb -o reports/my_report.pdf
```

### Full option reference

```
usage: nb2pdf_agent.py [-h] [-o OUTPUT] notebook

positional arguments:
  notebook              Path to the .ipynb file

options:
  -h, --help            show this help message and exit
  -o OUTPUT, --output OUTPUT
                        Output PDF path (default: <notebook_name>_report.pdf)
```

---

## Output Structure

The generated PDF contains:

1. **Cover Page** — Title, subtitle, generation date, kernel name, cell statistics
2. **Table of Contents** — Auto-extracted from markdown headings
3. **Notebook Content** — All cells in order:
   - Markdown cells → formatted prose with heading hierarchy
   - Code cells → dark syntax-highlighted blocks with `In [N]:` badges
   - Outputs → styled output boxes (`stdout`, `stderr`, error tracebacks, images)

---

## How It Works

```
.ipynb (JSON)
    │
    ▼
Parse cells ──► markdown cells ──► parse_markdown() ──► ReportLab Paragraphs
              ► code cells     ──► tokenize_python()  ──► Syntax-highlighted Preformatted
              ► outputs        ──► render_output()    ──► Styled output boxes / Images
    │
    ▼
Assemble story: Cover → TOC → Content
    │
    ▼
SimpleDocTemplate.build() ──► .pdf
```

---

## Project Structure

```
.
├── nb2pdf_agent.py      # Main agent script
├── README.md            # This file
└── sample_output.pdf    # Demo PDF generated from sample_notebook.ipynb
```

---

## Example

```bash
# Convert a data science notebook
python nb2pdf_agent.py analysis.ipynb

# Convert and save to a specific location
python nb2pdf_agent.py experiments/model_v3.ipynb -o reports/model_v3_report.pdf
```

---

## Notes

- Very long text outputs are truncated at 80 lines (with a truncation notice) to keep the PDF readable.
- Error tracebacks show the last 20 lines and strip ANSI colour codes.
- PNG images embedded in outputs are automatically scaled to fit within page margins.
- Raw cells are rendered in a monospace grey block.

---

*Built with ReportLab, Pygments, and Pillow.*
