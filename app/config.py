"""Configuration for the Village Bank Flask app.

Everything comes from environment variables (see .env.example).
Defaults run locally on SQLite with no IBM i needed. No password
is ever written in this file or in git; passwords live only in
the local .env file, which is git-ignored.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    # Environment: "development" (default, local) or "production"
    # (Render / live). In production a real secret key is required
    # — see app/__init__.py, which refuses to start without one.
    ENV = os.environ.get("VB_ENV", "development").lower()
    DEBUG = os.environ.get("VB_DEBUG", "0") == "1"
    SECRET_KEY = os.environ.get("VB_SECRET_KEY", "dev-only-change-me")
    # Database: "sqlite" (default, local) or "ibmi" (IBM i via ODBC).
    DB = os.environ.get("VB_DB", "sqlite").lower()
    SQLITE_PATH = os.environ.get(
        "VB_SQLITE_PATH", str(BASE_DIR / "instance" / "village-bank.db")
    )
    # IBM i / PUB400 via ODBC. UID is safe to set here; the password
    # must come from the environment (.env), never from git.
    ODBC_DSN = os.environ.get("VB_ODBC_DSN", "PUB400")
    ODBC_UID = os.environ.get("VB_ODBC_UID", "THET")
    ODBC_PASSWORD = os.environ.get("VB_ODBC_PASSWORD", "")
    # Demo staff login. Change in .env before any real use.
    STAFF_USER = os.environ.get("VB_STAFF_USER", "staff")
    STAFF_PASSWORD = os.environ.get("VB_STAFF_PASSWORD", "staff123")
    # Demo admin login (Phase 4 roles). The admin can change the
    # password, post monthly interest and view the audit log;
    # the staff login cannot. Change in .env before any real use.
    # Set VB_ADMIN_PASSWORD to a real value in production — see
    # app/__init__.py, which refuses the demo password there.
    ADMIN_USER = os.environ.get("VB_ADMIN_USER", "admin")
    ADMIN_PASSWORD = os.environ.get("VB_ADMIN_PASSWORD", "admin123")
