"""
reservoir.py — one place to read the data product. app.py and report.py use this.
Reads ONLY local files in data/reservoir/ (never Snowflake).
"""
import json
from decimal import Decimal
from pathlib import Path

import pandas as pd

import config

R = Path(__file__).parent / "data" / "reservoir"


def load(table: str) -> pd.DataFrame:
    path = R / f"{table.lower()}.parquet"
    if not path.exists():
        raise SystemExit(f"{path} not found. Run `python pipeline.py` (or tools/offline_demo.py) first.")
    df = pd.read_parquet(path)
    for col in df.columns:
        # Snowflake NUMBER can arrive as Decimal objects; charts need plain numbers
        if df[col].dtype == object and len(df) and isinstance(df[col].dropna().iloc[0], Decimal):
            df[col] = df[col].astype(float)
    if "MONTH" in df.columns:
        df["MONTH"] = pd.to_datetime(df["MONTH"])
    return df


def refreshed_at() -> str:
    return json.loads((R / "summary.json").read_text())["refreshed_at"]


def filter_options(df: pd.DataFrame):
    col = config.FILTER_COLUMN
    return ["ALL"] + (sorted(df[col].dropna().unique().tolist()) if col in df.columns else [])


def apply_filter(df: pd.DataFrame, value: str) -> pd.DataFrame:
    col = config.FILTER_COLUMN
    if value == "ALL" or col not in df.columns:
        return df
    return df[df[col] == value]
