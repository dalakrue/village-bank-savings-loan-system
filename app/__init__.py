"""Flask app factory for the Village Bank system.

create_app() builds the app, picks the database from the config
(VB_DB: "sqlite" by default, "ibmi" for IBM i via ODBC), and
registers the blueprints. Nothing here knows which database is
behind the repository interface - see app/repositories/base.py.

Production safety (Phase 2): in production (VB_ENV=production)
the app refuses to start with the default secret key, and debug
is off. /healthz answers without login so a host (Render) can
check the app is up.
"""

from flask import Flask, jsonify

from app.config import Config
from app.repositories.ibmi_odbc_repo import IbmiOdbcRepository
from app.repositories.sqlite_repo import SqliteRepository
from app.routes.accounts import accounts_bp
from app.routes.auth import auth_bp
from app.routes.customers import customers_bp
from app.routes.loans import loans_bp
from app.routes.reports import reports_bp
from app.routes.transactions import transactions_bp
from app.utils.format import format_kyat, format_money


def _make_repo(config: Config):
    if config.DB == "ibmi":
        return IbmiOdbcRepository(config.ODBC_DSN, config.ODBC_UID,
                                  config.ODBC_PASSWORD)
    return SqliteRepository(config.SQLITE_PATH)


def create_app(config_class=Config):
    if (config_class.ENV == "production"
            and config_class.SECRET_KEY == "dev-only-change-me"):
        raise ValueError(
            "VB_ENV=production needs a real VB_SECRET_KEY. "
            "Set it in the environment (Render dashboard / .env), "
            "never in git.")
    if (config_class.ENV == "production"
            and config_class.STAFF_PASSWORD == "staff123"):
        raise ValueError(
            "VB_ENV=production needs a real VB_STAFF_PASSWORD, "
            "not the demo password. Set it in the environment "
            "(Render dashboard / .env), never in git.")
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.config["STAFF_USER"] = config_class.STAFF_USER
    app.config["STAFF_PASSWORD"] = config_class.STAFF_PASSWORD

    repo = _make_repo(config_class)
    repo.init_db()
    app.extensions["repo"] = repo

    # Money is shown everywhere as "1,500,000.00 Ks" (see
    # app/utils/format.py). Templates use {{ amount | money }}.
    app.jinja_env.filters["money"] = format_money
    app.jinja_env.filters["kyat"] = format_kyat

    app.register_blueprint(auth_bp)
    app.register_blueprint(accounts_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(loans_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(reports_bp)

    @app.route("/healthz")
    def healthz():
        """No login needed: hosts use this to check the app is up."""
        return jsonify(status="ok")

    @app.teardown_appcontext
    def close_repo(_error=None):
        # SQLite connections are short-lived per app instance in this
        # foundation; the repository is closed when the app stops.
        pass

    return app
