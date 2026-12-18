"""
pipeline.py — run SQL in Snowflake -> quality checks -> extract to the reservoir.

Commands:
  python pipeline.py --render            Write final SQL to build/ (no Snowflake needed). Review it first!
  python pipeline.py --test-connection   Check your .env login works
  python pipeline.py --demo-seed         Create FAKE source data (only if SOURCE_DB starts with DEMO)
  python pipeline.py                     Full run: transform -> checks -> extract
  python pipeline.py --skip-transform    Only checks + extract (when someone else builds the marts)
"""
import argparse
import datetime as dt
import json
import re
from pathlib import Path

import config

ROOT = Path(__file__).parent
SQL_DIR = ROOT / "sql"
BUILD = ROOT / "build"
OUT = ROOT / "data" / "reservoir"

RULES = {"gt_zero": lambda v: v > 0, "eq_zero": lambda v: v == 0}
PLACEHOLDER = re.compile(r"\{\{\s*([A-Z0-9_]+)\s*\}\}")


# ---------------------------------------------------------------- render
def render(text: str) -> str:
    """Swap {{NAME}} for config.NAMES['NAME']. Stops if a name is missing."""
    def swap(match):
        key = match.group(1)
        if key not in config.NAMES:
            raise SystemExit(f"SQL uses {{{{{key}}}}} but config.NAMES has no '{key}'.")
        return str(config.NAMES[key])
    return PLACEHOLDER.sub(swap, text)


def mart_name(table: str) -> str:
    n = config.NAMES
    return f'{n["TARGET_DB"]}.{n["MART_SCHEMA"]}.{n["MART_PREFIX"]}{table}'


def sql_files(folder: Path):
    return sorted(folder.glob("*.sql"))


def write_rendered():
    BUILD.mkdir(exist_ok=True)
    for f in sql_files(SQL_DIR) + sql_files(SQL_DIR / "demo"):
        (BUILD / f.name).write_text(render(f.read_text()))
        print(f"[render] build/{f.name}")
    checks = "\n\n".join(f"-- {c['name']} (rule: {c['rule']})\n{render(c['sql'])};"
                         for c in config.CHECKS)
    (BUILD / "99_checks.sql").write_text(checks + "\n")
    print("[render] build/99_checks.sql")
    print("Open the build/ files and read them before running anything in Snowflake.")


# ---------------------------------------------------------------- steps
def run_folder(conn, folder: Path):
    for f in sql_files(folder):
        print(f"[transform] {f.name}")
        conn.execute_string(render(f.read_text()))


def run_checks(conn):
    failures = []
    for c in config.CHECKS:
        value = conn.cursor().execute(render(c["sql"])).fetchone()[0] or 0
        ok = RULES[c["rule"]](value)
        print(f"[check] {'PASS' if ok else 'FAIL'}  {c['name']}  (value={value})")
        if not ok:
            failures.append(c["name"])
    if failures:
        raise SystemExit(f"Quality checks failed: {failures}. Nothing was published.")


def check_no_pii(table: str, columns):
    bad = sorted(set(c.upper() for c in columns) & set(config.PII_COLUMNS))
    if bad:
        raise SystemExit(f"PII guardrail: {table} has {bad}. Mask or drop them in staging.")


def extract(conn):
    OUT.mkdir(parents=True, exist_ok=True)
    frames = {}
    for t in config.MARTS:
        cur = conn.cursor()
        cur.execute(f"SELECT * FROM {mart_name(t)}")
        df = cur.fetch_pandas_all()
        check_no_pii(t, df.columns)
        df.to_parquet(OUT / f"{t.lower()}.parquet", index=False)
        frames[t] = df
        print(f"[extract] {t}: {len(df):,} rows")
    return frames


def write_summary(frames):
    """Small, PII-free JSON for AI agents and other apps."""
    latest = {}
    for name, df in frames.items():
        if "MONTH" in df.columns and len(df):
            last = df[df["MONTH"] == df["MONTH"].max()].drop(columns=["LOADED_AT"], errors="ignore")
            latest[name] = last.head(50).to_dict(orient="records")
    summary = {
        "report": config.REPORT_TITLE,
        "refreshed_at": dt.datetime.now().isoformat(timespec="seconds"),
        "row_counts": {k: len(v) for k, v in frames.items()},
        "columns": {k: list(v.columns) for k, v in frames.items()},
        "latest_month": latest,
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
    print("[summary] data/reservoir/summary.json")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--test-connection", action="store_true")
    ap.add_argument("--demo-seed", action="store_true")
    ap.add_argument("--skip-transform", action="store_true")
    args = ap.parse_args()

    if args.render:
        write_rendered()
        return

    from db import get_conn  # imported here so --render works without Snowflake installed

    with get_conn() as conn:
        if args.test_connection:
            row = conn.cursor().execute(
                "SELECT CURRENT_USER(), CURRENT_ROLE(), CURRENT_WAREHOUSE(), CURRENT_DATABASE()"
            ).fetchone()
            print(f"Connected. user={row[0]} role={row[1]} warehouse={row[2]} database={row[3]}")
            return

        if args.demo_seed:
            if not str(config.NAMES["SOURCE_DB"]).upper().startswith("DEMO"):
                raise SystemExit("Refusing: --demo-seed only runs when SOURCE_DB starts with DEMO.")
            run_folder(conn, SQL_DIR / "demo")
            print("Fake demo data created.")
            return

        if not args.skip_transform:
            run_folder(conn, SQL_DIR)
        run_checks(conn)          # checks BEFORE extract: bad data never reaches reports
        frames = extract(conn)

    write_summary(frames)
    print("Pipeline finished OK")


if __name__ == "__main__":
    main()
