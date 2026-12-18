"""
tools/offline_demo.py — makes FAKE reservoir files so you can see the
dashboard and PDF without any Snowflake access.

  python tools/offline_demo.py
  streamlit run app.py
"""
import datetime as dt
import json
import random
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import config  # noqa: E402

OUT = ROOT / "data" / "reservoir"
OUT.mkdir(parents=True, exist_ok=True)
random.seed(7)

today = dt.date.today()
months = pd.date_range(end=pd.Timestamp(today).to_period("M").to_timestamp(), periods=6, freq="MS")
branches = ["BR01", "BR02", "BR03", "BR04", "BR05"]
products = {"CHECKING": 6_000, "SAVINGS": 14_000, "MONEY_MARKET": 38_000, "CD": 52_000}

dep_rows = []
for b in branches:
    for p, avg in products.items():
        accts = random.randint(60, 180)
        for i, m in enumerate(months):
            accts += random.randint(-4, 8)
            bal = round(accts * avg * (1 + 0.015 * i) * random.uniform(0.92, 1.08), 2)
            dep_rows.append({"BRANCH_CODE": b, "PRODUCT_TYPE": p, "MONTH": m.date(),
                             "ACCOUNTS": accts, "TOTAL_BALANCE": bal,
                             "AVG_BALANCE": round(bal / accts, 2),
                             "AS_OF_DATE": today, "LOADED_AT": dt.datetime.now()})

txn_rows = []
for ch in ["BRANCH", "ATM", "MOBILE", "ONLINE", "ACH"]:
    for t in ["DEPOSIT", "WITHDRAWAL", "TRANSFER", "FEE"]:
        for m in months:
            n = random.randint(200, 3000) if t != "FEE" else random.randint(20, 200)
            amt = round(n * (random.uniform(30, 60) if t == "FEE" else random.uniform(150, 900)), 2)
            txn_rows.append({"CHANNEL": ch, "TXN_TYPE": t, "MONTH": m.date(),
                             "TXN_COUNT": n, "TOTAL_AMOUNT": amt,
                             "AS_OF_DATE": today, "LOADED_AT": dt.datetime.now()})

pd.DataFrame(dep_rows).to_parquet(OUT / "deposits_by_branch_month.parquet", index=False)
pd.DataFrame(txn_rows).to_parquet(OUT / "txn_by_channel_month.parquet", index=False)
(OUT / "summary.json").write_text(json.dumps({
    "report": config.REPORT_TITLE + " (OFFLINE DEMO — FAKE DATA)",
    "refreshed_at": dt.datetime.now().isoformat(timespec="seconds"),
    "row_counts": {"DEPOSITS_BY_BRANCH_MONTH": len(dep_rows), "TXN_BY_CHANNEL_MONTH": len(txn_rows)},
}, indent=2))
print("Fake reservoir written to data/reservoir/. Now run: streamlit run app.py")
