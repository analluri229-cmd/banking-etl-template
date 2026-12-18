-- =====================================================================
-- 00_demo_source.sql — FAKE bank data for practicing in a personal
-- Snowflake trial. Every name, number and balance here is random.
-- pipeline.py --demo-seed refuses to run this unless SOURCE_DB starts with DEMO.
-- NEVER run this in a real bank account.
-- =====================================================================

CREATE DATABASE IF NOT EXISTS {{SOURCE_DB}};
CREATE SCHEMA IF NOT EXISTS {{SOURCE_DB}}.{{SOURCE_SCHEMA}};

CREATE OR REPLACE TABLE {{SOURCE_DB}}.{{SOURCE_SCHEMA}}.{{SRC_ACCOUNTS}} AS
SELECT
    ROW_NUMBER() OVER (ORDER BY SEQ4())                                         AS ACCOUNT_ID,
    LPAD(TO_VARCHAR(UNIFORM(100000000, 999999999, RANDOM())), 12, '0')          AS ACCOUNT_NUMBER,
    UNIFORM(1, 1500, RANDOM())                                                  AS CUSTOMER_ID,
    'Fake Customer ' || TO_VARCHAR(SEQ4())                                      AS CUSTOMER_NAME,
    ARRAY_CONSTRUCT('BR01', 'BR02', 'BR03', 'BR04', 'BR05')[UNIFORM(0, 4, RANDOM())]::VARCHAR AS BRANCH_CODE,
    ARRAY_CONSTRUCT('CHECKING', 'SAVINGS', 'MONEY_MARKET', 'CD')[UNIFORM(0, 3, RANDOM())]::VARCHAR AS PRODUCT_TYPE,
    DATEADD(DAY, -UNIFORM(200, 2000, RANDOM()), CURRENT_DATE())                 AS OPEN_DATE,
    'OPEN'                                                                      AS STATUS
FROM TABLE(GENERATOR(ROWCOUNT => 2000));

CREATE OR REPLACE TABLE {{SOURCE_DB}}.{{SOURCE_SCHEMA}}.{{SRC_BALANCES}} AS
SELECT
    a.ACCOUNT_ID,
    d.BALANCE_DATE,
    (UNIFORM(100, 50000, RANDOM()) + UNIFORM(0, 99, RANDOM()) / 100)::NUMBER(38,2) AS LEDGER_BALANCE
FROM {{SOURCE_DB}}.{{SOURCE_SCHEMA}}.{{SRC_ACCOUNTS}} a
CROSS JOIN (
    SELECT DATEADD(DAY, -ROW_NUMBER() OVER (ORDER BY SEQ4()) + 1, CURRENT_DATE()) AS BALANCE_DATE
    FROM TABLE(GENERATOR(ROWCOUNT => 180))
) d;

CREATE OR REPLACE TABLE {{SOURCE_DB}}.{{SOURCE_SCHEMA}}.{{SRC_TRANSACTIONS}} AS
SELECT
    ROW_NUMBER() OVER (ORDER BY SEQ8())                                         AS TXN_ID,
    UNIFORM(1, 2000, RANDOM())                                                  AS ACCOUNT_ID,
    DATEADD(MINUTE, -UNIFORM(0, 259200, RANDOM()), CURRENT_TIMESTAMP())::TIMESTAMP_NTZ AS TXN_TS,
    ARRAY_CONSTRUCT('DEPOSIT', 'WITHDRAWAL', 'TRANSFER', 'FEE')[UNIFORM(0, 3, RANDOM())]::VARCHAR AS TXN_TYPE,
    ARRAY_CONSTRUCT('BRANCH', 'ATM', 'MOBILE', 'ONLINE', 'ACH')[UNIFORM(0, 4, RANDOM())]::VARCHAR AS CHANNEL,
    (UNIFORM(5, 5000, RANDOM()) + UNIFORM(0, 99, RANDOM()) / 100)::NUMBER(38,2)  AS AMOUNT
FROM TABLE(GENERATOR(ROWCOUNT => 50000));
