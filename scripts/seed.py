"""Create / migrate the local Village Bank database, idempotently.

    python scripts/seed.py            create tables + seed sample data
    python scripts/seed.py --fresh    delete the local DB first, then seed

Safe to run twice: tables are created IF NOT EXISTS and the seed
rows use INSERT OR IGNORE (db/schema.sql), so a second run adds
nothing and changes nothing. It prints the counts after seeding
so you can check the result by eye. This script only touches
the local SQLite database (VB_SQLITE_PATH) — the IBM i tables
are created by db/ibmi-ddl.sql in ACS Run SQL Scripts, whose
seed rows are guarded the same way (WHERE NOT EXISTS).
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import Config  # noqa: E402
from app.repositories.sqlite_repo import SqliteRepository  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", action="store_true",
                        help="Delete the local SQLite file first.")
    args = parser.parse_args()

    db_path = Path(Config.SQLITE_PATH)
    if args.fresh and db_path.exists():
        db_path.unlink()
        print(f"Deleted {db_path} (--fresh).")

    repo = SqliteRepository(str(db_path))
    repo.init_db()   # first run: create + seed
    repo.init_db()   # second run: proves idempotency, adds nothing
    customers = repo.list_customers()
    accounts = repo.list_accounts()
    loans = repo.list_loans()
    print(f"Database: {db_path}")
    print(f"Customers: {len(customers)}")
    print(f"Savings accounts: {len(accounts)}")
    print(f"Loans: {len(loans)}")
    for account in accounts:
        print(f"  {account.account_no}: {account.balance} MMK")
    repo.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
