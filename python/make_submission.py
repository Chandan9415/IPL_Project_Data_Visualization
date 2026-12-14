"""
Build the files for the HCL LMS upload (accepted types: pdf, docx, xlsx, csv) into submission/.

    01_Project_Report.pdf      README + all documentation + ER diagram + EDA charts + Power BI guide
    02_Code_Appendix.pdf       every Python, SQL, test and DAX file
    03_Analysis_Notebook.pdf   the executed notebook
    04_Results.xlsx            KPI tables and reconciliation results, one sheet each
Usage (after data_cleaning.py, validate_sql.py and the notebook have run):
    python python/make_submission.py
"""
import html
import re
import subprocess
from pathlib import Path

import markdown
import pandas as pd
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_for_filename

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission"
DOCS = ROOT / "documentation"
BROWSERS = [Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")]

CSS = """
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #222; }
h1 { color: #1d3c78; border-bottom: 2px solid #e8a317; padding-bottom: 4px; page-break-before: always; }
h1.first, .cover h1 { page-break-before: avoid; }
h2 { color: #1d3c78; margin-top: 1.4em; }
table { border-collapse: collapse; margin: 8px 0; font-size: 9pt; }
th, td { border: 1px solid #bbb; padding: 3px 7px; }
th { background: #eef2f6; }
img { max-width: 100%; display: block; margin: 8px auto; }
pre, code { font-family: Consolas, monospace; font-size: 8.5pt; }
pre { background: #f6f8fa; padding: 8px; white-space: pre-wrap; word-break: break-all; }
.cover { text-align: center; padding-top: 180px; }
.cover h1 { border: none; font-size: 26pt; }
.cover p { font-size: 13pt; }
@page { size: A4; margin: 16mm 14mm; }
"""

COVER = """<div class="cover">
<h1>IPL Cricket Player Performance Dashboard</h1>
<p>HCL Data Analyst Project - Sports &amp; Entertainment</p>
<p>Submitted by: Chandan</p>
<p>Tools: Python (pandas), Oracle SQL 21c XE, Power BI Desktop</p>
<p>Data: IPL Complete Dataset 2008-2024 (Kaggle / Cricsheet), 1,095 matches, 260,920 deliveries</p>
<p style="margin-top:60px;font-size:10pt">Contents: 1. Overview and results &middot; 2. Problem statement &middot; 3. KPI definitions
&middot; 4. System architecture &middot; 5. ER diagram &middot; 6. Data-quality report &middot; 7. Verification report
&middot; 8. Acceptance testing &middot; 9. Insights and EDA charts &middot; 10. Power BI guide &middot; 11. Demo video script
&middot; Code: 02_Code_Appendix.pdf</p>
</div>"""

ER_MD = "# Star Schema ER Diagram\n\n![ER diagram](ER_diagram.png)\n"
EDA_MD = "# EDA Charts\n\n" + "\n".join(
    f"![{p.stem}](../screenshots/{p.name})" for p in sorted((ROOT / "screenshots").glob("*.png")))

REPORT_PARTS = [  # (markdown file or text, folder its image paths are relative to)
    (ROOT / "README.md", ROOT),
    (DOCS / "problem_statement.md", DOCS),
    (DOCS / "KPI_definitions.md", DOCS),
    (DOCS / "system_architecture.md", DOCS),
    (ER_MD, DOCS),
    (DOCS / "data_quality_report.md", DOCS),
    (DOCS / "verification_report.md", DOCS),
    (DOCS / "acceptance_testing_report.md", DOCS),
    (DOCS / "insights.md", DOCS),
    (EDA_MD, DOCS),
    (ROOT / "powerbi" / "powerbi_dashboard_guide.md", ROOT / "powerbi"),
    (DOCS / "demo_video_script.md", DOCS),
]


def md_to_html(source, base):
    text = source.read_text(encoding="utf-8") if isinstance(source, Path) else source
    text = re.sub(r"```mermaid.*?```", "", text, flags=re.S)       # mermaid does not render in a PDF
    text = re.sub(r"(?m)^(\s*)[-*] ", r"\n\1- ", text)               # markdown needs a blank line before lists
    body = markdown.markdown(text, extensions=["tables", "fenced_code"])
    return re.sub(r'src="(?!http)([^"]+)"', lambda m: f'src="{(base / m.group(1)).resolve().as_uri()}"', body)


def to_pdf(html_text, pdf_path):
    tmp = pdf_path.with_suffix(".html")
    tmp.write_text(html_text, encoding="utf-8")
    browser = next(b for b in BROWSERS if b.exists())
    subprocess.run([str(browser), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf_path}", tmp.resolve().as_uri()], check=True, capture_output=True)
    tmp.unlink()
    print(f"  {pdf_path.name:<28} {pdf_path.stat().st_size / 1e6:.1f} MB")


def page(title, body, extra_css=""):
    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{title}</title>" \
           f"<style>{CSS}{extra_css}</style></head><body>{body}</body></html>"


def report():
    parts = [md_to_html(src, base) for src, base in REPORT_PARTS]
    to_pdf(page("Project Report", COVER + "".join(parts)), OUT / "01_Project_Report.pdf")


def code_appendix():
    files = sorted((ROOT / "python").glob("*.py")) + sorted((ROOT / "sql").glob("*.sql")) + \
        sorted((ROOT / "tests").glob("*.py")) + [ROOT / "powerbi" / "dax_measures.dax"]
    fmt = HtmlFormatter(style="friendly")
    body = ['<h1 class="first">Code Appendix</h1><p>All source files: Python (<code>python/</code>), Oracle SQL '
            '(<code>sql/</code>), tests (<code>tests/</code>) and Power BI DAX measures.</p><ul>']
    body += [f"<li>{f.relative_to(ROOT).as_posix()}</li>" for f in files] + ["</ul>"]
    for f in files:
        code = f.read_text(encoding="utf-8")
        try:
            lexer = get_lexer_for_filename(f.name)
        except Exception:                      # .dax has no lexer: show it as plain text
            body.append(f"<h2>{f.relative_to(ROOT).as_posix()}</h2><pre>{html.escape(code)}</pre>")
            continue
        body.append(f"<h2>{f.relative_to(ROOT).as_posix()}</h2>{highlight(code, lexer, fmt)}")
    extra = fmt.get_style_defs(".highlight") + " h2 { page-break-before: always; }"
    to_pdf(page("Code Appendix", "".join(body), extra), OUT / "02_Code_Appendix.pdf")


def notebook():
    subprocess.run([str(ROOT.parent / "credit-card-fraud-analysis" / ".venv" / "Scripts" / "jupyter")
                    if not (ROOT / ".venv").exists() else str(ROOT / ".venv" / "Scripts" / "jupyter"),
                    "nbconvert", "--to", "html", str(ROOT / "notebooks" / "IPL_Analysis.ipynb"),
                    "--output-dir", str(OUT), "--output", "03_Analysis_Notebook"], check=True, capture_output=True)
    html_path = OUT / "03_Analysis_Notebook.html"
    to_pdf(html_path.read_text(encoding="utf-8"), OUT / "03_Analysis_Notebook.pdf")
    html_path.unlink(missing_ok=True)


def results_xlsx():
    proc, res = ROOT / "data" / "processed", DOCS / "results"
    sheets = {"career_batting": proc / "summary_career_batting.csv",
              "career_bowling": proc / "summary_career_bowling.csv",
              "season_batting": proc / "summary_season_batting.csv",
              "season_bowling": proc / "summary_season_bowling.csv",
              "benchmark_players": res / "benchmark_players.csv",
              "sql_vs_python": res / "sql_vs_python.csv",
              "tied_rank_test": res / "tied_bowlers_rank.csv"}
    path = OUT / "04_Results.xlsx"
    with pd.ExcelWriter(path, engine="openpyxl") as xl:
        for name, f in sheets.items():
            df = pd.read_csv(f)
            df.to_excel(xl, sheet_name=name, index=False)
            ws = xl.sheets[name]
            for i, col in enumerate(df.columns, start=1):   # rough auto-width
                width = max(len(str(col)), *(len(str(v)) for v in df[col].head(200))) + 2
                ws.column_dimensions[ws.cell(1, i).column_letter].width = min(width, 40)
            ws.freeze_panes = "A2"
    print(f"  {path.name:<28} {path.stat().st_size / 1e3:.0f} KB")


def main():
    OUT.mkdir(exist_ok=True)
    report()
    code_appendix()
    notebook()
    results_xlsx()


if __name__ == "__main__":
    main()
