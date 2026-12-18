# Adapting this template to your bank's Snowflake

Your bank will have its own names for everything. This template is built so those differences land in **two places only**:

1. **`config.py` → `NAMES`**: where things are (databases, schemas, table names, prefixes)
2. **`sql/01_staging.sql`**: what the source columns are called

Everything after staging (marts, checks, Python, dashboard, PDF) uses the template's own stable names, so it keeps working no matter what the source looks like.

---

## 1. Questions to ask your Snowflake admin / data team

Copy this list into an email or Teams message:

```text
1. Which ROLE should I use for development? Is it read-only on source data?
2. Which WAREHOUSE should I use (and is there a size/credit limit)?
3. Which DATABASE + SCHEMA can I CREATE views/tables in for development (sandbox/dev)?
4. Where do the source tables live (database.schema), and what are they called?
5. Naming conventions: prefixes/suffixes for views and tables? (e.g. V_, VW_, STG_, _DIM, _FACT, RPT_)
6. How do I sign in from Python: SSO (externalbrowser), key-pair, or something else?
7. Are scheduled jobs allowed from a laptop, or should they run in Snowflake Tasks / another scheduler?
8. Which columns count as PII/NPI and must never leave Snowflake unmasked?
9. What time zone are timestamps stored in?
10. Is there a data owner I should confirm business definitions with (e.g. what counts as an "active" account)?
```

## 2. Map their answers into `config.py`

Example: suppose the admin says source data is in `EDW_PROD.CORE_BANKING`, you may build in `ANALYTICS_DEV.YOUR_NAME_SANDBOX`, views use a `VW_` prefix, and report tables use `RPT_`.

```python
NAMES = {
    "SOURCE_DB": "EDW_PROD",
    "SOURCE_SCHEMA": "CORE_BANKING",
    "SRC_ACCOUNTS": "DIM_ACCOUNT",
    "SRC_BALANCES": "FACT_DAILY_BALANCE",
    "SRC_TRANSACTIONS": "FACT_TRANSACTION",

    "TARGET_DB": "ANALYTICS_DEV",
    "STAGING_SCHEMA": "YOUR_NAME_SANDBOX",
    "MART_SCHEMA": "YOUR_NAME_SANDBOX",   # same schema is fine; prefixes keep them apart

    "STG_PREFIX": "VW_STG_",
    "MART_PREFIX": "RPT_",

    "BANK_TZ": "America/Chicago",
}
```

> These names are only an example of the shape. Use the real ones your admin gives you.

If the schema already exists and you can't create schemas, delete the `CREATE SCHEMA IF NOT EXISTS` lines from the SQL files.

## 3. Map their column names in `sql/01_staging.sql`

Only change the **left side** of each `AS`. Keep the right side the same.

```sql
-- Template:
    ACCOUNT_ID                       AS ACCOUNT_ID,
    RIGHT(ACCOUNT_NUMBER, 4)         AS ACCOUNT_LAST4,
    UPPER(TRIM(BRANCH_CODE))         AS BRANCH_CODE,

-- Your bank (example):
    ACCT_KEY                         AS ACCOUNT_ID,
    RIGHT(ACCT_NBR, 4)               AS ACCOUNT_LAST4,
    UPPER(TRIM(BRANCH_ID))           AS BRANCH_CODE,
```

If a needed column doesn't exist (e.g. no `STATUS`), either find the equivalent or replace it with a constant and a comment: `'UNKNOWN' AS STATUS  -- TODO: no status column in source`.

## 4. Verify before running anything

```bash
python pipeline.py --render
```

Open the files in `build/`. Paste the SELECT parts into a Snowsight worksheet first to confirm they run and return sensible rows. Only then run `python pipeline.py`.

## 5. If you can't create anything in Snowflake

Some banks only let analysts read. In that case:

- Ask the data team to create the staging views and marts from `build/01_staging.sql` and `build/02_marts.sql` (they can review it like any SQL request).
- Set `TARGET_DB` / `MART_SCHEMA` / `MART_PREFIX` to wherever they put them.
- Run `python pipeline.py --skip-transform`, which only reads.

## 6. Different marts than the examples?

The two example marts (deposits by branch, transactions by channel) are starting points. To swap or add one:

1. Write it in `sql/02_marts.sql` with a `-- Grain:` comment.
2. Add its name (without prefix) to `config.MARTS`.
3. Add at least a "not empty" and a "grain unique" check to `config.CHECKS`.
4. Update `views.py` to show it.
