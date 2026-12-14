"""Build RAPPORT_FINAL.pdf from RAPPORT_FINAL.md (python-markdown + headless Chrome).
Usage: python docs/rapport/build_pdf.py [path-to-chrome]"""
import re
import subprocess
import sys
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
CHROME = sys.argv[1] if len(sys.argv) > 1 else r'C:\Program Files\Google\Chrome\Application\chrome.exe'

CSS = """
@page { size: A4; margin: 20mm 18mm 20mm 18mm; }
body { font-family: 'Segoe UI', Calibri, Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #1d2433; }
h1 { font-size: 18pt; color: #14213d; border-bottom: 2px solid #14213d; padding-bottom: 4px; margin-top: 0;
     page-break-before: always; }
h2 { font-size: 13pt; color: #14213d; margin-top: 18px; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 9pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th, td { border: 1px solid #c9d1de; padding: 4px 6px; vertical-align: top; text-align: left; }
th { background: #eef2f8; }
code { font-family: Consolas, monospace; font-size: 8.8pt; background: #f2f4f8; padding: 0 2px; }
pre { background: #f2f4f8; padding: 8px; font-size: 8.5pt; white-space: pre; overflow: hidden; }
.cover { text-align: center; padding-top: 60mm; page-break-after: always; }
.cover h1 { font-size: 34pt; border: none; page-break-before: avoid; }
.cover h2 { font-size: 16pt; font-weight: 400; margin-bottom: 40mm; }
.toc-page { page-break-after: always; }
img { max-width: 100%; }
.toc-page h2 { font-size: 18pt; }
"""

src = (HERE / 'RAPPORT_FINAL.md').read_text(encoding='utf-8')
src = re.sub(r'^---\n.*?\n---\n', '', src, flags=re.S)          # drop front matter
html = markdown.markdown(src, extensions=['tables', 'fenced_code', 'md_in_html', 'attr_list'])
page = f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>AccessNode - Rapport</title><style>{CSS}</style></head><body>{html}</body></html>'
out_html = HERE / 'RAPPORT_FINAL.html'
out_html.write_text(page, encoding='utf-8')
out_pdf = HERE / 'RAPPORT_FINAL.pdf'
subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                f'--print-to-pdf={out_pdf}', out_html.as_uri()], check=True, capture_output=True)
print(out_pdf, out_pdf.stat().st_size, 'bytes')
