import argparse
import sqlite3
from pathlib import Path


def create_financial_db(db_path: str):
    """Create a minimal SQLite DB containing the net revenue figures needed
    to compute the 2007-2008 percent change.
    
    Schema
    -------
    financial_net_revenue
        year INTEGER PRIMARY KEY
        net_revenue_millions REAL
    """
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1️⃣  Schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_net_revenue (
            year                  INTEGER PRIMARY KEY,
            net_revenue_millions  REAL
        );
        """
    )

    # ------------------------------------------------------------------
    # 2️⃣  Seed data
    # ------------------------------------------------------------------
    rows = [
        (2007, 442.3),
        (2008, 440.9),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO financial_net_revenue (year, net_revenue_millions) VALUES (?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


# -----------------------------------------------------------------------
# CLI entry-point (‼️ harness expects a --db_path flag)
# -----------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Generate the SQLite database used by the synthetic environment.

    NOTE: The evaluation harness passes the output location via the flag
    `--db_path`.  We still support the legacy `--output` flag as an alias so
    either name will work.
    """

    parser = argparse.ArgumentParser(description="Generate a synthetic SQLite DB with net-revenue figures.")

    parser.add_argument(
        "--db_path",
        "--output",  # backward-compat alias
        dest="db_path",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )

    args = parser.parse_args()
    create_financial_db(args.db_path)


if __name__ == "__main__":
    main()
