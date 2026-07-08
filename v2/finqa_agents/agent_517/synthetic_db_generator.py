import argparse
import sqlite3

"""
This script generates a minimal SQLite database that is sufficient to answer the
question: "what are long term debt payments in the next three years , in thousands?"

Schema (for now):
    LongTermDebtMaturities
        year        INTEGER  PRIMARY KEY
        amount_k    INTEGER  -- amount already expressed in thousands

Rows are the synthetic counterpart of the amounts disclosed in the financial
statement excerpt.
"""

# ---------------------------------------------------------------------------
# Hard-coded synthetic data (in thousands)
# ---------------------------------------------------------------------------
DATA = [
    (2017, 307_403),
    (2018, 828_084),
    (2019, 724_899),
    (2020, 795_000),
    (2021, 1_674_548),
]


def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS LongTermDebtMaturities (
            year      INTEGER PRIMARY KEY,
            amount_k  INTEGER NOT NULL
        );
        """
    )

    # Populate with the synthetic data
    cur.executemany(
        "INSERT OR REPLACE INTO LongTermDebtMaturities (year, amount_k) VALUES (?, ?);",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
