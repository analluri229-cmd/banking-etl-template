"""
charts.py — every chart lives here. app.py AND report.py both use these,
so the dashboard and the PDF always match.
"""
import plotly.express as px

W, H = 700, 320   # FIXED size: fits a Letter page. Do not switch to autosize.


def _style(fig, title, money_axis=None):
    fig.update_layout(
        title=title, width=W, height=H, template="simple_white",
        margin=dict(l=60, r=20, t=50, b=40),
        font=dict(family="Arial", size=12), legend_title_text="",
    )
    if money_axis == "x":
        fig.update_xaxes(tickformat="$,.0f")
    elif money_axis == "y":
        fig.update_yaxes(tickformat="$,.0f")
    return fig


def money_bar(df, category, value, title):
    """Horizontal bar of a money column summed by a category."""
    d = df.groupby(category, as_index=False)[value].sum().sort_values(value)
    fig = px.bar(d, x=value, y=category, orientation="h", text_auto="$,.0f")
    return _style(fig, title, money_axis="x")


def money_trend(df, date_col, value, color, title):
    """Line chart of a money column over time, one line per `color` group."""
    d = df.groupby([date_col, color], as_index=False)[value].sum().sort_values(date_col)
    fig = px.line(d, x=date_col, y=value, color=color, markers=True)
    return _style(fig, title, money_axis="y")


def stacked_bar(df, category, value, color, title, money=True):
    """Vertical stacked bar, e.g. transaction $ by channel split by type."""
    d = df.groupby([category, color], as_index=False)[value].sum()
    fig = px.bar(d, x=category, y=value, color=color)
    return _style(fig, title, money_axis="y" if money else None)
