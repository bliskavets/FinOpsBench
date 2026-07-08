import argparse
import sqlite3
from pathlib import Path

# --------------------------------------------------------------------------------------
# Synthetic DB generator (baseline version)
# --------------------------------------------------------------------------------------
# This generator builds the *minimal* schema & data that are strictly required to answer
# the target question: "what percentage of operating leases are due after 2019?".
#
# Design choices
# 1. A single table – `commitments` – in the narrow (tidy-data) format where each row
#    represents one (commitment_type, year_bucket) observation.
# 2. `year_bucket` is a TEXT column that can take the values: "2015", "2016", "2017",
#    "2018", "2019", "thereafter", "total".
# 3. Only data for the commitment_type = "operating leases" are inserted because, in the
#    base environment, nothing else is needed to compute the requested percentage.
# --------------------------------------------------------------------------------------

def build_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commitments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            commitment_type TEXT NOT NULL,
            year_bucket    TEXT NOT NULL,
            amount_musd    REAL NOT NULL  -- amounts are expressed in millions USD
        )
        """
    )

    # Insert the operating-lease numbers taken from the scenario’s table.
    data = [
        ("operating leases", "2015", 427),
        ("operating leases", "2016", 399),
        ("operating leases", "2017", 366),
        ("operating leases", "2018", 311),
        ("operating leases", "2019", 251),
        ("operating leases", "thereafter", 1050),
        ("operating leases", "total", 2804),
    ]
    cur.executemany(
        "INSERT INTO commitments (commitment_type, year_bucket, amount_musd) VALUES (?,?,?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start from a clean slate

    build_db(db_path)


if __name__ == "__main__":
    main()
