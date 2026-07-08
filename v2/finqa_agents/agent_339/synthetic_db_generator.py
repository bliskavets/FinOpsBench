import argparse
import sqlite3
from pathlib import Path

"""
This script generates a very small sqlite database that contains only the
information strictly required to answer the current question:
"What would be the gain/loss if all marketable securities are sold at fair value?"

The gain / loss is simply (sum(fair_value) - sum(cost)).

Schema (initial version):
-------------------------------------------------
MarketableSecurities (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    category          TEXT NOT NULL,               -- e.g. "under 1 year (current)"
    cost_millions     REAL NOT NULL,               -- historical cost in millions
    fair_value_millions REAL NOT NULL              -- fair value in millions
)
-------------------------------------------------
Only two data rows are needed to replicate the scenario; the aggregated row
("total") is *not* stored because it can be recomputed when needed.
"""

def create_schema_and_seed(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS MarketableSecurities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            cost_millions REAL NOT NULL,
            fair_value_millions REAL NOT NULL
        )
        """
    )

    # Remove any pre-existing data for idempotency
    cur.execute("DELETE FROM MarketableSecurities")

    # Seed minimal data based on scenario
    securities_data = [
        ("under 1 year (current)", 25.4, 25.4),
        ("equity securities", 0.3, 3.5),
    ]

    cur.executemany(
        "INSERT INTO MarketableSecurities (category, cost_millions, fair_value_millions) VALUES (?, ?, ?)",
        securities_data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Create synthetic finance DB for marketable securities question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output sqlite database file")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # If an old DB file exists, remove it so we start fresh
    if db_path.exists():
        db_path.unlink()

    create_schema_and_seed(db_path)

if __name__ == "__main__":
    main()
