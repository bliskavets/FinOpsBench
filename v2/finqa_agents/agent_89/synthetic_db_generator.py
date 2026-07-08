import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a SQLite database with the minimal schema needed to answer the
    percentage-of-debt-due question. The schema purposefully stays small at
    this stage (it will become more complex in the augmented version)."""

    # Remove existing DB so that reruns start from a clean slate
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table 1: yearly (and thereafter) maturities of non-recourse debt
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE maturities (
            year TEXT PRIMARY KEY,
            amount_millions INTEGER  -- stored as whole USD millions
        )
        """
    )

    maturities_data = [
        ("2012", 2152),
        ("2013", 1389),
        ("2014", 1697),
        ("2015", 851),
        ("2016", 2301),
        ("thereafter", 7698),
    ]
    cur.executemany("INSERT INTO maturities VALUES (?, ?)", maturities_data)

    # ------------------------------------------------------------------
    # Table 2: aggregate totals (could hold other totals in the future)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE totals (
            label TEXT PRIMARY KEY,
            total_amount_millions INTEGER
        )
        """
    )

    cur.execute(
        "INSERT INTO totals VALUES (?, ?)",
        ("total_non_recourse_debt", 16088),
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored",
    )
    args = parser.parse_args()

    create_database(args.output)
