import argparse
import sqlite3

"""
synthetic_db_generator.py
------------------------
Creates a small SQLite database that contains exactly the facts necessary to
answer the question about accumulated amortization at the end of 2007 for the
intangible-asset portfolio of American Tower Corporation.

Schema
======
1. intangible_assets  – accumulated amortisation balances that already exist.
   Columns:
       id INTEGER PRIMARY KEY
       year INTEGER            — reporting year (e.g., 2005)
       accumulated_thousand REAL  — accumulated amortisation balance, in THOUSANDS of USD.

2. amortisation_schedule – annual amortisation charges (actual & forecast).
   Columns:
       id INTEGER PRIMARY KEY
       year INTEGER            — year the amortisation charge relates to
       amortisation_million REAL — charge for the year, in MILLIONS of USD
       is_actual INTEGER       — 1 if actual, 0 if forecast/expected
       note TEXT               — free-form comment (not required for reasoning, but realistic)

Only the rows strictly needed for the computation are inserted.  Extra noise or
complexity will be introduced later in the augmented generator.
"""

def build_database(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS intangible_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            accumulated_thousand REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS amortisation_schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            amortisation_million REAL NOT NULL,
            is_actual INTEGER NOT NULL CHECK(is_actual IN (0,1)),
            note TEXT
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Populate tables with the essential data
    # ------------------------------------------------------------------
    # Accumulated amortisation balance that exists at year-end 2005.
    # Figure taken from the scenario: 646,560 (in thousands).
    cur.execute(
        """INSERT INTO intangible_assets (year, accumulated_thousand)
               VALUES (?, ?);""",
        (2005, 646_560)
    )

    # Annual amortisation charges (in millions) quoted in the scenario.
    amortisation_rows = [
        (2005, 136.0, 1, "Actual amortisation expense"),
        (2004, 97.8, 1, "Actual amortisation expense"),
        (2006, 183.6, 0, "Expected amortisation expense"),
        (2007, 178.3, 0, "Expected amortisation expense"),
    ]

    cur.executemany(
        """INSERT INTO amortisation_schedule (year, amortisation_million, is_actual, note)
               VALUES (?, ?, ?, ?);""",
        amortisation_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for accumulated amortisation problem.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
