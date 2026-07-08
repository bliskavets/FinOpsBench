import argparse
import os
import sqlite3


def create_db(db_path: str) -> None:
    """Create a synthetic SQLite database containing the minimal schema and
    rows necessary to answer the question (change in net assets from 2007 to
    2008 for the General Mills Savings Plan).
    """
    # Ensure idempotency – remove any pre-existing file so we always generate
    # the same fresh database when this script is run multiple times.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema – intentionally *minimal* for the core task.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE plan_assets (
            plan_name TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            net_assets_million REAL NOT NULL,
            PRIMARY KEY (plan_name, fiscal_year)
        );
        """
    )

    # Core rows required to derive the answer plus a distractor row.
    cur.executemany(
        """
        INSERT INTO plan_assets (plan_name, fiscal_year, net_assets_million)
        VALUES (?, ?, ?);
        """,
        [
            ("General Mills Savings Plan", 2007, 2303.0),
            ("General Mills Savings Plan", 2008, 2309.9),
            # Distractor – irrelevant to the target computation
            ("Hourly Employee Savings Plan", 2008, 16.0),
        ],
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate the synthetic SQLite database used by the agent environment.")

    # Historically the harness may pass either --db_path or --output. We accept
    # both for robustness.
    parser.add_argument(
        "--db_path",
        "--output",
        dest="db_path",
        default="synthetic_finance.db",
        help="Filesystem path where the SQLite DB will be written.",
    )

    args = parser.parse_args()

    create_db(args.db_path)
    print(f"Synthetic database created at: {args.db_path}")