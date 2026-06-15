#!/usr/bin/env python3
"""Convert a Markdown file to a clean PDF via markdown2 + Playwright Chromium.

Usage:
    python3 md_to_pdf.py /path/to/input.md /path/to/output.pdf

Requires: markdown2, playwright, chromium
"""

import sys
import markdown2
from playwright.sync_api import sync_playwright

CSS = """
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
    font-family: 'Segoe UI', 'Inter', sans-serif;
    font-size: 9.5pt; line-height: 1.45; color: #1a1a2e;
    padding: 25px 35px; max-width: 800px; margin: 0 auto;
}
h1 { font-size: 17pt; font-weight: 700; color: #16213e; border-bottom: 3px solid #0f3460; padding-bottom: 6px; margin-bottom: 4px; }
h2 { font-size: 12pt; font-weight: 700; color: #0f3460; margin-top: 18px; margin-bottom: 6px; padding-bottom: 3px; border-bottom: 1px solid #ddd; }
h3 { font-size: 10.5pt; font-weight: 600; color: #533483; margin-top: 12px; margin-bottom: 3px; }
p { margin-bottom: 5px; }
table { width: 100%; border-collapse: collapse; margin: 6px 0 12px 0; font-size: 9pt; page-break-inside: avoid; }
th { background: #0f3460; color: white; padding: 5px 8px; text-align: left; font-weight: 600; }
td { padding: 3px 8px; border-bottom: 1px solid #e8e8e8; }
tr:nth-child(even) td { background: #f8f9fc; }
code { background: #f0f0f5; padding: 1px 4px; border-radius: 2px; font-size: 8.5pt; }
strong { color: #16213e; }
hr { border: none; border-top: 1px solid #ddd; margin: 12px 0; }
.footer { margin-top: 24px; padding-top: 8px; border-top: 1px solid #ccc; font-size: 7.5pt; color: #999; text-align: center; }
"""

def md_to_pdf(input_path: str, output_path: str):
    with open(input_path) as f:
        md = f.read()
    
    html_body = markdown2.markdown(md, extras=['tables', 'fenced-code-blocks', 'header-ids'])
    
    full_html = f"""<!DOCTYPE html>
<html lang="fr">
<head><meta charset="utf-8"><style>{CSS}</style></head>
<body>{html_body}</body>
</html>"""
    
    import tempfile, os
    with tempfile.NamedTemporaryFile(suffix='.html', delete=False, mode='w') as f:
        f.write(full_html)
        html_path = f.name
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(f'file://{html_path}', wait_until='networkidle')
            page.pdf(
                path=output_path,
                format='A4',
                margin={'top': '15mm', 'bottom': '15mm', 'left': '12mm', 'right': '12mm'},
                print_background=True,
            )
            browser.close()
    finally:
        os.unlink(html_path)
    
    print(f"✅ PDF saved: {output_path}")

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: md_to_pdf.py <input.md> <output.pdf>")
        sys.exit(1)
    md_to_pdf(sys.argv[1], sys.argv[2])
