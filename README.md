# Banking ETL Template

Snowflake → SQL (staging → marts) → Python checks + extract → local data reservoir → Streamlit dashboard + print-perfect PDF + JSON for AI agents.

```
Snowflake source tables (READ ONLY)
        │   sql/01_staging.sql   rename, cast, mask PII      ← the ONLY file that knows source column names
        ▼
STAGING views
        │   sql/02_marts.sql     business-ready tables
        ▼
MART tables  (the data product)
        │   pipeline.py          quality checks → extract
        ▼
data/reservoir/*.parquet + summary.json
        ├── app.py      dashboard
        ├── report.py   PDF
        └── summary.json for agents
```

All Snowflake names (databases, schemas, prefixes, source tables) live in **`config.py`**. SQL files use `{{PLACEHOLDERS}}`, so your bank's naming conventions mean editing one file, not hunting through code.

---

## Step 1: Install (one time)

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Mac:
source .venv/bin/activate

pip install -r requirements.txt
python -m playwright install chromium
```

## Step 2: See it work with NO Snowflake (2 minutes)

```bash
python tools/offline_demo.py
streamlit run app.py
```

This uses fake data. Click **Make printable PDF** to test the PDF.

## Step 3: Practice on a personal Snowflake trial (fake bank data)

```bash
copy .env.example .env      # Mac: cp .env.example .env
# fill in .env (trial account; SSO line can be replaced with a password)
python pipeline.py --test-connection
python pipeline.py --demo-seed      # creates FAKE accounts/balances/transactions
python pipeline.py                  # transform -> checks -> extract
streamlit run app.py
```

## Step 4: Point it at your bank's Snowflake

Read **`docs/NAMING.md`** first. It lists the questions to ask your Snowflake admin and exactly which lines to change.

```bash
python pipeline.py --render         # writes final SQL to build/ — review it, no Snowflake touched
python pipeline.py --test-connection
python pipeline.py                  # only after the SQL in build/ looks right
```

If you're not allowed to create objects and someone else builds the marts:

```bash
python pipeline.py --skip-transform   # checks + extract only
```

## Step 5: Make PDFs

```bash
python report.py                 # whole bank
python report.py --filter BR01   # one branch
```

## Step 6: Schedule it (Windows)

Task Scheduler → **Create Basic Task** → Daily → **Start a program** → `run_pipeline.bat`.

Scheduled runs can't click an SSO browser pop-up, so they usually need a key-pair service account. Ask your admin.

---

## Which file do I change?

| I want to... | Edit |
|---|---|
| Match my bank's database/schema/table names | `config.py` → `NAMES` |
| Map different source column names | `sql/01_staging.sql` (left side of each `AS`) |
| Add a new business table | `sql/02_marts.sql` + `config.py` → `MARTS` + a check in `CHECKS` |
| Change KPIs or charts (screen AND PDF) | `views.py` |
| Add a chart type | `charts.py` |
| Add a data quality rule | `config.py` → `CHECKS` |
| Block another sensitive column | `config.py` → `PII_COLUMNS` |

## Guardrails built in

- Source tables are never written to.
- PII (private customer data) is masked in staging, and the pipeline **stops** if a PII column name reaches a mart.
- Money stays `NUMBER(38,2)` (exact decimals).
- Quality checks run **before** extract, so if any check fails, nothing is published.
- Every mart has `AS_OF_DATE` and `LOADED_AT` columns.
- Every query is tagged with `QUERY_TAG` so admins can trace it.
- `--demo-seed` refuses to run unless the source database name starts with `DEMO`.

## Using GitHub Copilot

`.github/copilot-instructions.md` is read automatically by Copilot in VS Code. Start with:

```text
Follow .github/copilot-instructions.md. Do Step 1 (Discovery) only, then stop and show me docs/DISCOVERY.md.
```
