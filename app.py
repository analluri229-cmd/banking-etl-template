"""
app.py — Streamlit dashboard. Run:  streamlit run app.py
Reads ONLY data/reservoir/. Never queries Snowflake.
"""
import subprocess
import sys
from pathlib import Path

import streamlit as st

import config
import reservoir
from views import build_view

ROOT = Path(__file__).parent
st.set_page_config(page_title=config.REPORT_TITLE, layout="wide")

options = reservoir.filter_options(reservoir.load(config.MARTS[0]))
choice = st.sidebar.selectbox(config.FILTER_COLUMN, options)
st.sidebar.caption(f"Data as of {reservoir.refreshed_at()}")

view = build_view(choice)

st.title(config.REPORT_TITLE)
for col, (label, value) in zip(st.columns(len(view["kpis"])), view["kpis"]):
    col.metric(label, value)

for fig in view["figures"]:
    st.plotly_chart(fig)

st.subheader("Detail")
st.dataframe(view["table"], hide_index=True)

# PDF is built in a separate process: Playwright's sync API can't run inside Streamlit.
if st.button("Make printable PDF"):
    with st.spinner("Building PDF..."):
        res = subprocess.run([sys.executable, str(ROOT / "report.py"), "--filter", choice],
                             capture_output=True, text=True, cwd=ROOT)
    if res.returncode == 0:
        pdf = Path(res.stdout.strip().splitlines()[-1])
        st.download_button("Download PDF", pdf.read_bytes(),
                           file_name=pdf.name, mime="application/pdf")
    else:
        st.error(res.stderr)
