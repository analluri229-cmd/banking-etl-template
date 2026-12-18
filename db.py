"""
db.py — Snowflake connection. Reads everything from .env (never hard-code secrets).

Supported sign-in methods (set in .env):
  - SSO in a browser:   SNOWFLAKE_AUTHENTICATOR=externalbrowser   (most common at banks)
  - Key-pair:           SNOWFLAKE_PRIVATE_KEY_FILE=path/to/rsa_key.p8
  - Password:           SNOWFLAKE_PASSWORD=...   (often blocked once MFA is required)
"""
import os
import snowflake.connector
from dotenv import load_dotenv

load_dotenv()


def get_conn():
    args = {
        "account": os.getenv("SNOWFLAKE_ACCOUNT"),
        "user": os.getenv("SNOWFLAKE_USER"),
        "authenticator": os.getenv("SNOWFLAKE_AUTHENTICATOR"),
        "password": os.getenv("SNOWFLAKE_PASSWORD"),
        "private_key_file": os.getenv("SNOWFLAKE_PRIVATE_KEY_FILE"),
        "private_key_file_pwd": os.getenv("SNOWFLAKE_PRIVATE_KEY_PASSPHRASE"),
        "warehouse": os.getenv("SNOWFLAKE_WAREHOUSE"),
        "database": os.getenv("SNOWFLAKE_DATABASE"),
        "role": os.getenv("SNOWFLAKE_ROLE"),
    }
    args = {k: v for k, v in args.items() if v}
    missing = [k for k in ("account", "user") if k not in args]
    if missing:
        raise SystemExit(f"Missing in .env: {missing}. Copy .env.example to .env and fill it in.")
    # QUERY_TAG lets your Snowflake admins see which queries came from this project
    args["session_parameters"] = {"QUERY_TAG": os.getenv("SNOWFLAKE_QUERY_TAG", "banking-etl-template")}
    return snowflake.connector.connect(**args)
