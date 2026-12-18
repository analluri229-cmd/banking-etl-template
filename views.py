"""
views.py — WHAT the report shows (KPIs + charts), defined once.
app.py and report.py both call build_view(), so screen and PDF always match.
To change the report, edit THIS file only.
"""
import charts
import reservoir


def build_view(filter_value="ALL"):
    dep = reservoir.apply_filter(reservoir.load("DEPOSITS_BY_BRANCH_MONTH"), filter_value)
    txn = reservoir.load("TXN_BY_CHANNEL_MONTH")   # bank-wide (no branch column)

    last_month = dep["MONTH"].max()
    dep_last = dep[dep["MONTH"] == last_month]
    txn_last = txn[txn["MONTH"] == txn["MONTH"].max()]

    total = dep_last["TOTAL_BALANCE"].sum()
    accounts = int(dep_last["ACCOUNTS"].sum())

    kpis = [
        ("Month", last_month.strftime("%b %Y")),
        ("Total deposits", f"${total:,.0f}"),
        ("Accounts", f"{accounts:,}"),
        ("Avg balance", f"${(total / accounts if accounts else 0):,.0f}"),
        ("Txn volume (bank-wide)", f"${txn_last['TOTAL_AMOUNT'].sum():,.0f}"),
    ]

    figures = [
        charts.money_bar(dep_last, "BRANCH_CODE", "TOTAL_BALANCE",
                         f"Month-end deposits by branch ({last_month:%b %Y})"),
        charts.money_trend(dep, "MONTH", "TOTAL_BALANCE", "PRODUCT_TYPE",
                           "Month-end deposits by product"),
        charts.stacked_bar(txn_last, "CHANNEL", "TOTAL_AMOUNT", "TXN_TYPE",
                           "Transaction $ by channel (latest month, bank-wide)"),
    ]

    table = (dep_last.drop(columns=["AS_OF_DATE", "LOADED_AT"], errors="ignore")
                     .sort_values("TOTAL_BALANCE", ascending=False))
    table = table.assign(MONTH=table["MONTH"].dt.strftime("%Y-%m"),
                         TOTAL_BALANCE=table["TOTAL_BALANCE"].map("${:,.2f}".format),
                         AVG_BALANCE=table["AVG_BALANCE"].map("${:,.2f}".format))

    return {"kpis": kpis, "figures": figures, "table": table}
