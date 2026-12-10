"""Flask app factory for the Village Bank system.

create_app() builds the app, picks the database from the config
(VB_DB: "sqlite" by default, "ibmi" for IBM i via ODBC), and
registers the blueprints. Nothing here knows which database is
behind the repository interface - see app/repositories/base.py.
"""

from flask import Flask

from app.config import Config
from app.repositories.ibmi_odbc_repo import IbmiOdbcRepository
from app.repositories.sqlite_repo import SqliteRepository
from app.routes.accounts import accounts_bp
from app.routes.auth import auth_bp
from app.routes.loans import loans_bp


def _make_repo(config: Config):
    if config.DB == "ibmi":
        return IbmiOdbcRepository(config.ODBC_DSN, config.ODBC_UID,
                                  config.ODBC_PASSWORD)
    return SqliteRepository(config.SQLITE_PATH)


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.config["STAFF_USER"] = config_class.STAFF_USER
    app.config["STAFF_PASSWORD"] = config_class.STAFF_PASSWORD

    repo = _make_repo(config_class)
    repo.init_db()
    app.extensions["repo"] = repo

    app.register_blueprint(auth_bp)
    app.register_blueprint(accounts_bp)
    app.register_blueprint(loans_bp)

    @app.teardown_appcontext
    def close_repo(_error=None):
        # SQLite connections are short-lived per app instance in this
        # foundation; the repository is closed when the app stops.
        pass

    return app
