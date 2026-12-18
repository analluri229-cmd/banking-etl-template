# Copilot Instructions — Banking ETL Template

Read this whole file before writing code. Work ONE step at a time. After each step run its CHECK. If a CHECK fails, STOP and report. If something is unknown, look in the repo or ask the human. NEVER guess names, columns, or business rules.

---

## 0. How this repo works (do not change the design)

```
Source tables (READ ONLY)
  → sql/01_staging.sql   (adapter: rename, cast, mask PII)
  → sql/02_marts.sql     (data product tables)
  → pipeline.py          (render {{PLACEHOLDERS}} → run SQL → checks → extract)
  → data/reservoir/*.parquet + summary.json
  → views.py (KPIs + charts, defined once) → app.py (Streamlit) and report.py (PDF)
```

FILE OWNERSHIP — edit ONLY the file that owns the change:

| Change | File |
|---|---|
| Database / schema / table names, prefixes | `config.py` → `NAMES` |
| Source column names | `sql/01_staging.sql` (LEFT side of `AS` only) |
| New / changed mart | `sql/02_marts.sql`, `config.py` → `MARTS`, `CHECKS` |
| KPIs, which charts appear | `views.py` |
| New chart type | `charts.py` |
| Snowflake login | `.env` (never committed) |

DO NOT EDIT unless the human asks: `pipeline.py`, `db.py`, `reservoir.py`, `report.py`, `app.py`.

---

## 1. Banking guardrails (every step)

MUST:
- Write Snowflake names ONLY as `{{PLACEHOLDERS}}` in SQL. Add new names to `config.NAMES`.
- Keep money as `NUMBER(38,2)`. Never FLOAT.
- Mask PII in staging: `RIGHT(<acct col>, 4) AS ACCOUNT_LAST4`; drop names, SSN/TIN, DOB, address, phone, email.
- Put a `-- Grain: one row per ...` comment above every view/table.
- Add `AS_OF_DATE` and `LOADED_AT` to every mart.
- Use `NULLIF(denominator, 0)` on every division.
- List columns explicitly. No `SELECT *` in SQL files.
- Add any new sensitive column name to `config.PII_COLUMNS`.

MUST NOT:
- Write to, alter, or drop source tables.
- Put credentials, account identifiers, or real customer data in any file except `.env`.
- Print or log PII.
- Run `--demo-seed` against a real bank database.
- Remove a quality check to make the pipeline pass.

---

## 2. Steps

### Step 1 — Discovery (write no code)
Fill in `docs/DISCOVERY.md` from what the human provides: access details, each source table's grain, key, date column + time zone, money columns, PII columns, column mapping, business questions, planned marts.
CHECK: every source table has grain, key, PII list, and a full column mapping. Missing → STOP and ask.

### Step 2 — Names
Update `config.NAMES` with the real database, schema, table names, and prefixes from DISCOVERY.md.
CHECK: `python pipeline.py --render` succeeds and `build/` has no `{{` left:
```bash
python pipeline.py --render
findstr /C:"{{" build\*.sql        # Windows (Mac: grep "{{" build/*.sql) — must print nothing
```

### Step 3 — Staging
Edit `sql/01_staging.sql`. Change ONLY the left side of each `AS` to the bank's source column. Keep the aliases.
CHECK: `--render` again; the human pastes each staging SELECT from `build/01_staging.sql` into Snowsight and confirms rows return and no PII column appears.

### Step 4 — Marts
Edit `sql/02_marts.sql` only if the business questions need different marts. Pattern:
```sql
-- Grain: one row per <DIM1> x <DIM2> x MONTH.
CREATE OR REPLACE TABLE {{TARGET_DB}}.{{MART_SCHEMA}}.{{MART_PREFIX}}<NAME> AS
SELECT
    <DIM1>,
    <DIM2>,
    DATE_TRUNC('MONTH', <DATE>)                         AS MONTH,
    COUNT(DISTINCT <KEY>)                               AS <COUNT_NAME>,
    SUM(<MONEY>)::NUMBER(38,2)                          AS <TOTAL_NAME>,
    CURRENT_DATE()                                      AS AS_OF_DATE,
    CURRENT_TIMESTAMP()                                 AS LOADED_AT
FROM {{TARGET_DB}}.{{STAGING_SCHEMA}}.{{STG_PREFIX}}<STAGING_VIEW>
GROUP BY <DIM1>, <DIM2>, DATE_TRUNC('MONTH', <DATE>);
```
Then add the mart name (WITHOUT prefix) to `config.MARTS`, and add to `config.CHECKS`:
- a `gt_zero` "not empty" check
- an `eq_zero` "grain unique" check
- an `eq_zero` money tie-out (staging total minus mart total) for each money column
Before any JOIN, confirm the joined table is one row per join key (add an `eq_zero` uniqueness check for it).
CHECK: `python pipeline.py --render` succeeds; human reviews `build/02_marts.sql` and `build/99_checks.sql`.

### Step 5 — Run
```bash
python pipeline.py --test-connection
python pipeline.py
```
CHECK: every line says `PASS`, ends with `Pipeline finished OK`. A `FAIL` means fix the SQL or ask the data owner — never delete the check.

### Step 6 — Views (screen + PDF)
Edit `views.py` `build_view()` to return:
- `kpis`: list of `(label, formatted_string)`
- `figures`: list of Plotly figures from `charts.py`
- `table`: a DataFrame (format money as strings)
Load data only via `reservoir.load("<MART_NAME>")`. Set `config.FILTER_COLUMN` to a column in `config.MARTS[0]`.
CHECK:
```bash
python report.py
streamlit run app.py
```
PDF: no chart split across pages, colors visible, numbers match the dashboard.

### Step 7 — Report back
Tell the human: files changed, marts built (with grain), check results, and every assumption made (time zone, definitions, missing columns).

---

## 3. Print-fidelity rules (never remove from report.py)
`@page { size: Letter }`, `print-color-adjust: exact`, `break-inside: avoid` on each block, `thead { display: table-header-group }`, fixed chart width 700px in `charts.py`, Plotly `staticPlot: True`, Playwright `print_background=True, prefer_css_page_size=True`.
