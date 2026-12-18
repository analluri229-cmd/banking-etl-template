"""
config.py — the ONLY file you edit to match your bank's Snowflake naming.

Every SQL file uses {{PLACEHOLDERS}}. pipeline.py swaps them for the values
below before anything runs. Run `python pipeline.py --render` to see the
final SQL without touching Snowflake.
"""

REPORT_TITLE = "Deposits & Transactions Report"

# ---------------------------------------------------------------------------
# 1. SNOWFLAKE OBJECT NAMES  (change these to your bank's conventions)
# ---------------------------------------------------------------------------
NAMES = {
    # Where the raw data lives (READ ONLY — this project never writes here)
    "SOURCE_DB": "DEMO_BANK",
    "SOURCE_SCHEMA": "CORE",
    "SRC_ACCOUNTS": "ACCOUNTS",
    "SRC_BALANCES": "DAILY_BALANCES",
    "SRC_TRANSACTIONS": "TRANSACTIONS",

    # Where this project is allowed to build (ask your Snowflake admin)
    "TARGET_DB": "DEMO_BANK",
    "STAGING_SCHEMA": "STAGING",
    "MART_SCHEMA": "MART",

    # Prefixes your team uses for object names ("" = none)
    "STG_PREFIX": "STG_",
    "MART_PREFIX": "",

    # Time zone the bank reports in
    "BANK_TZ": "America/Chicago",
}

# ---------------------------------------------------------------------------
# 2. MART TABLES TO EXTRACT  (names WITHOUT the prefix; prefix is added for you)
# ---------------------------------------------------------------------------
MARTS = ["DEPOSITS_BY_BRANCH_MONTH", "TXN_BY_CHANNEL_MONTH"]

# The column the dashboard / PDF lets you filter by
FILTER_COLUMN = "BRANCH_CODE"

# ---------------------------------------------------------------------------
# 3. PII GUARDRAIL — pipeline stops if any extracted table has these columns
# ---------------------------------------------------------------------------
PII_COLUMNS = [
    "ACCOUNT_NUMBER", "CUSTOMER_NAME", "FIRST_NAME", "LAST_NAME", "SSN", "TIN",
    "TAX_ID", "DOB", "DATE_OF_BIRTH", "ADDRESS", "ADDRESS_LINE_1", "EMAIL",
    "PHONE", "ROUTING_NUMBER", "CARD_NUMBER",
]

# ---------------------------------------------------------------------------
# 4. QUALITY CHECKS — each SQL returns ONE number; rule says what is OK.
#    They run AFTER transform and BEFORE extract. Any FAIL = nothing published.
# ---------------------------------------------------------------------------
_STG = "{{TARGET_DB}}.{{STAGING_SCHEMA}}.{{STG_PREFIX}}"
_MART = "{{TARGET_DB}}.{{MART_SCHEMA}}.{{MART_PREFIX}}"

CHECKS = [
    {"name": "accounts: one row per ACCOUNT_ID",
     "sql": f"SELECT COUNT(*) FROM (SELECT ACCOUNT_ID FROM {_STG}ACCOUNTS "
            f"GROUP BY ACCOUNT_ID HAVING COUNT(*) > 1)",
     "rule": "eq_zero"},
    {"name": "deposits mart is not empty",
     "sql": f"SELECT COUNT(*) FROM {_MART}DEPOSITS_BY_BRANCH_MONTH",
     "rule": "gt_zero"},
    {"name": "deposits mart grain is unique (branch x product x month)",
     "sql": f"SELECT COUNT(*) FROM (SELECT BRANCH_CODE, PRODUCT_TYPE, MONTH "
            f"FROM {_MART}DEPOSITS_BY_BRANCH_MONTH "
            f"GROUP BY 1, 2, 3 HAVING COUNT(*) > 1)",
     "rule": "eq_zero"},
    {"name": "transactions: money ties out staging vs mart",
     "sql": f"SELECT ABS((SELECT COALESCE(SUM(AMOUNT), 0) FROM {_STG}TRANSACTIONS) "
            f"- (SELECT COALESCE(SUM(TOTAL_AMOUNT), 0) FROM {_MART}TXN_BY_CHANNEL_MONTH))",
     "rule": "eq_zero"},
]
