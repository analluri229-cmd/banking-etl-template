-- =====================================================================
-- 02_marts.sql — the DATA PRODUCT layer.
-- Reads ONLY from staging. Never reads source tables directly.
-- Every table: written grain, money as NUMBER(38,2), AS_OF_DATE + LOADED_AT.
-- =====================================================================

CREATE SCHEMA IF NOT EXISTS {{TARGET_DB}}.{{MART_SCHEMA}};

-- Grain: one row per BRANCH_CODE x PRODUCT_TYPE x MONTH.
-- Uses each account's LAST balance in the month (month-end balance).
CREATE OR REPLACE TABLE {{TARGET_DB}}.{{MART_SCHEMA}}.{{MART_PREFIX}}DEPOSITS_BY_BRANCH_MONTH AS
WITH month_end AS (
    SELECT ACCOUNT_ID, BALANCE_DATE, LEDGER_BALANCE
    FROM {{TARGET_DB}}.{{STAGING_SCHEMA}}.{{STG_PREFIX}}DAILY_BALANCES
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY ACCOUNT_ID, DATE_TRUNC('MONTH', BALANCE_DATE)
        ORDER BY BALANCE_DATE DESC) = 1
)
SELECT
    a.BRANCH_CODE,
    a.PRODUCT_TYPE,
    DATE_TRUNC('MONTH', m.BALANCE_DATE)                         AS MONTH,
    COUNT(DISTINCT m.ACCOUNT_ID)                                AS ACCOUNTS,
    SUM(m.LEDGER_BALANCE)::NUMBER(38,2)                         AS TOTAL_BALANCE,
    ROUND(SUM(m.LEDGER_BALANCE)
          / NULLIF(COUNT(DISTINCT m.ACCOUNT_ID), 0), 2)         AS AVG_BALANCE,
    CURRENT_DATE()                                              AS AS_OF_DATE,
    CURRENT_TIMESTAMP()                                         AS LOADED_AT
FROM month_end m
JOIN {{TARGET_DB}}.{{STAGING_SCHEMA}}.{{STG_PREFIX}}ACCOUNTS a
  ON a.ACCOUNT_ID = m.ACCOUNT_ID          -- safe: accounts is 1 row per ACCOUNT_ID (checked)
GROUP BY a.BRANCH_CODE, a.PRODUCT_TYPE, DATE_TRUNC('MONTH', m.BALANCE_DATE);

-- Grain: one row per CHANNEL x TXN_TYPE x MONTH.
CREATE OR REPLACE TABLE {{TARGET_DB}}.{{MART_SCHEMA}}.{{MART_PREFIX}}TXN_BY_CHANNEL_MONTH AS
SELECT
    CHANNEL,
    TXN_TYPE,
    DATE_TRUNC('MONTH', TXN_DATE)                               AS MONTH,
    COUNT(*)                                                    AS TXN_COUNT,
    SUM(AMOUNT)::NUMBER(38,2)                                   AS TOTAL_AMOUNT,
    CURRENT_DATE()                                              AS AS_OF_DATE,
    CURRENT_TIMESTAMP()                                         AS LOADED_AT
FROM {{TARGET_DB}}.{{STAGING_SCHEMA}}.{{STG_PREFIX}}TRANSACTIONS
GROUP BY CHANNEL, TXN_TYPE, DATE_TRUNC('MONTH', TXN_DATE);
