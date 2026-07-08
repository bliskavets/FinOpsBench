import argparse
import sqlite3
from pathlib import Path

"""
Synthetic DB Generator for the MAA stock-based compensation scenario.
Only the information that is strictly required to answer the question is
encoded.  We model the Monte-Carlo valuation assumptions table as a simple
`assumptions` table that stores, for every (year, metric), either a single
value or a range [min_value, max_value].  For the current task the agent will
need the 2018 risk-free rate range, so we populate the three years 2016-2018
with the values given in the prompt.
"""

def create_schema(con: sqlite3.Connection) -> None:
    cur = con.cursor()
    # A single table is enough for this step.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS assumptions (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            min_value REAL,   -- nullable: present when a range is given
            max_value REAL,   -- nullable: present when a range is given
            single_value REAL, -- nullable: present when only one figure exists
            PRIMARY KEY (year, metric)
        );
        """
    )
    con.commit()


def populate_data(con: sqlite3.Connection) -> None:
    data = [
        # year, metric, min, max, single
        (2018, "risk_free_rate", 1.61, 2.14, None),
        (2017, "risk_free_rate", 0.65, 1.57, None),
        (2016, "risk_free_rate", 0.49, 1.27, None),
        (2018, "dividend_yield", None, None, 3.884),
        (2017, "dividend_yield", None, None, 3.573),
        (2016, "dividend_yield", None, None, 3.634),
        (2018, "volatility_min", 15.05, None, None),  # we store min and max volatility separately for simplicity
        (2018, "volatility_max", 17.18, None, None),
        # Additional dummy assumption rows can be added if desired
    ]

    con.executemany(
        """
        INSERT OR REPLACE INTO assumptions (year, metric, min_value, max_value, single_value)
        VALUES (?, ?, ?, ?, ?);
        """,
        data,
    )
    con.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be created.")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # ensure a clean slate

    con = sqlite3.connect(str(db_path))
    try:
        create_schema(con)
        populate_data(con)
        print(f"Synthetic database successfully generated at {db_path.resolve()}")
    finally:
        con.close()


if __name__ == "__main__":
    main()
