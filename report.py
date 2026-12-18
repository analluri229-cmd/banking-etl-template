"""
report.py — builds a print-perfect PDF from the reservoir.

  python report.py                 # whole bank
  python report.py --filter BR01   # one branch (value of config.FILTER_COLUMN)

The LAST line printed is always the PDF path (app.py relies on this).
"""
import argparse
import datetime as dt
from html import escape
from pathlib import Path
from string import Template

from playwright.sync_api import sync_playwright

import config
import reservoir
from views import build_view

REPORTS = Path(__file__).parent / "reports"

# Print-fidelity rules — do not remove: @page size, print-color-adjust,
# break-inside: avoid on every block, repeating table headers.
PAGE = Template("""<!doctype html><html><head><meta charset="utf-8">
<style>
  @page { size: Letter; margin: 0.6in; }
  body { font-family: Arial, sans-serif; color: #222;
         -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  h1 { margin: 0; font-size: 22px; }
  .sub { color: #666; margin: 4px 0 16px; font-size: 12px; }
  .kpis { display: flex; gap: 10px; margin-bottom: 16px; }
  .kpi { flex: 1; border: 1px solid #ddd; border-radius: 6px; padding: 8px; font-size: 11px; color: #555; }
  .kpi b { display: block; font-size: 17px; color: #111; margin-top: 2px; }
  .block { break-inside: avoid; page-break-inside: avoid; margin-bottom: 16px; }
  table { border-collapse: collapse; width: 100%; font-size: 10.5px; }
  th { background: #f3f4f6; }
  th, td { border-bottom: 1px solid #e5e7eb; padding: 4px 6px; text-align: left; }
  thead { display: table-header-group; }
  tr { break-inside: avoid; }
  .foot { color: #999; font-size: 9px; margin-top: 18px; }
</style></head><body>
  <h1>$title</h1>
  <div class="sub">Data as of $refreshed · Printed $printed · $filter_label: $filter_value</div>
  <div class="kpis">$kpis</div>
  $blocks
  <div class="block"><h3>Detail</h3>$table</div>
  <div class="foot">Internal use only. Contains aggregated data and no customer PII.</div>
</body></html>""")


def build_html(filter_value="ALL"):
    view = build_view(filter_value)
    kpis = "".join(f'<div class="kpi">{escape(k)}<b>{escape(v)}</b></div>' for k, v in view["kpis"])
    blocks = "".join(
        '<div class="block">'
        + fig.to_html(full_html=False, include_plotlyjs=(i == 0), config={"staticPlot": True})
        + "</div>"
        for i, fig in enumerate(view["figures"])
    )
    return PAGE.substitute(
        title=escape(config.REPORT_TITLE), refreshed=reservoir.refreshed_at(),
        printed=dt.date.today().isoformat(), filter_label=config.FILTER_COLUMN,
        filter_value=escape(filter_value), kpis=kpis, blocks=blocks,
        table=view["table"].to_html(index=False),
    )


def make_pdf(filter_value="ALL") -> Path:
    REPORTS.mkdir(exist_ok=True)
    safe = "".join(ch for ch in filter_value if ch.isalnum() or ch in "-_") or "ALL"
    out = REPORTS / f"report_{safe}_{dt.date.today()}.pdf"
    html = build_html(filter_value)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(html, wait_until="load")
        page.wait_for_timeout(1500)   # let Plotly finish drawing
        page.pdf(path=str(out), print_background=True, prefer_css_page_size=True)
        browser.close()
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--filter", default="ALL")
    print(make_pdf(ap.parse_args().filter))
