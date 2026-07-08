import argparse
import sqlite3
from pathlib import Path

"""Synthetic DB Generator (basic version)

This script creates a minimal SQLite database that contains just enough
information to answer the question:
    "What was the average stock price in 2019? ($)"

The required calculation is:
    average price = aggregate cost (in millions USD) / shares repurchased (in millions)

Hence we store, for each fiscal year, the *number of shares repurchased*
(in millions) and the *aggregate cost* (in millions of USD).

For realism, the table also includes the surrounding years (2017, 2018),
but nothing more.  Augmented complexity will be added in a later step.
"""

def create_db(db_path: Path) -> None:
    """Create the SQLite database with the repurchase data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Start fresh if script is re-run -------------------------------------------------
    cur.execute("DROP TABLE IF EXISTS repurchase_activity")

    # Table schema --------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE repurchase_activity (
            fiscal_year     INTEGER PRIMARY KEY,
            shares_million  REAL    NOT NULL,   -- Number of shares repurchased (millions)
            cost_million    REAL    NOT NULL,   -- Aggregate cost (USD millions)
            remarks         TEXT                -- Free-form notes (optional)
        );
        """
    )

    # Data rows -----------------------------------------------------------------------
    data_rows = [
        (2017, 1.8,  93.0,  "Source: FY2017 10-K"),
        (2018, 3.4, 195.1,  "Source: FY2018 10-K"),
        (2019, 2.1,  88.6,  "Source: FY2019 10-K")
    ]
    cur.executemany(
        "INSERT INTO repurchase_activity (fiscal_year, shares_million, cost_million, remarks) VALUES (?, ?, ?, ?);",
        data_rows,
    )

    conn.commit()
    conn.close()


def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Generate the synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)
    print(f"Synthetic database created at: {db_path}")


if __name__ == "__main__":
    main()
