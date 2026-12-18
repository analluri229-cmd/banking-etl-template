-- =====================================================================
-- 01_staging.sql — the ADAPTER layer.
-- This is the ONLY SQL file that should know your source column names.
-- If your bank's tables use different column names, change the LEFT side
-- of each "AS" below. Keep the RIGHT side (the alias) exactly the same,
-- and everything downstream keeps working.
-- Rules: rename, cast, trim, mask PII. No aggregation here.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS {{TARGET_DB}}.{{STAGING_SCHEMA}};

-- Grain: one row per account.
-- PII: account number masked to last 4; customer name dropped.
CREATE OR REPLACE VIEW {{TARGET_DB}}.{{STAGING_SCHEMA}}.{{STG_PREFIX}}ACCOUNTS AS
SELECT
    ACCOUNT_ID                       AS ACCOUNT_ID,
    RIGHT(ACCOUNT_NUMBER, 4)         AS ACCOUNT_LAST4,
    CUSTOMER_ID                      AS CUSTOMER_ID,
    UPPER(TRIM(BRANCH_CODE))         AS BRANCH_CODE,
    UPPER(TRIM(PRODUCT_TYPE))        AS PRODUCT_TYPE,
    TO_DATE(OPEN_DATE)               AS OPEN_DATE,
    UPPER(TRIM(STATUS))              AS STATUS
FROM {{SOURCE_DB}}.{{SOURCE_SCHEMA}}.{{SRC_ACCOUNTS}}
WHERE ACCOUNT_ID IS NOT NULL;

-- Grain: one row per account per calendar day ({{BANK_TZ}} calendar dates).
CREATE OR REPLACE VIEW {{TARGET_DB}}.{{STAGING_SCHEMA}}.{{STG_PREFIX}}DAILY_BALANCES AS
SELECT
    ACCOUNT_ID                       AS ACCOUNT_ID,
    TO_DATE(BALANCE_DATE)            AS BALANCE_DATE,
    LEDGER_BALANCE::NUMBER(38,2)     AS LEDGER_BALANCE
FROM {{SOURCE_DB}}.{{SOURCE_SCHEMA}}.{{SRC_BALANCES}}
WHERE ACCOUNT_ID IS NOT NULL;

-- Grain: one row per transaction.
-- ASSUMPTION: TXN_TS is stored in bank-local time ({{BANK_TZ}}). Confirm with the data owner.
CREATE OR REPLACE VIEW {{TARGET_DB}}.{{STAGING_SCHEMA}}.{{STG_PREFIX}}TRANSACTIONS AS
SELECT
    TXN_ID                           AS TXN_ID,
    ACCOUNT_ID                       AS ACCOUNT_ID,
    TO_DATE(TXN_TS)                  AS TXN_DATE,
    UPPER(TRIM(TXN_TYPE))            AS TXN_TYPE,
    UPPER(TRIM(CHANNEL))             AS CHANNEL,
    AMOUNT::NUMBER(38,2)             AS AMOUNT
FROM {{SOURCE_DB}}.{{SOURCE_SCHEMA}}.{{SRC_TRANSACTIONS}}
WHERE TXN_ID IS NOT NULL;
