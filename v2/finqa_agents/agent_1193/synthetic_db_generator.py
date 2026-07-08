import argparse
import sqlite3
from pathlib import Path

"""
This script synthesises a **minimal** sqlite database that contains exactly the
pieces of structured information required to calculate the percentage change in
rental expense the prompt asks for:

1. "rental_expenses" – historical rental expenses for the company.
2. "future_minimum_payments" – the company’s disclosed minimum operating-lease
   commitments by fiscal year.

The numbers match the figures embedded in the narrative & table of the
scenario so that downstream evaluation logic can reproduce the ground-truth
answer.
"""

def build_db(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()  # start fresh every time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1. Historical rental expenses (amounts already expressed in millions).
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE rental_expenses (
            fiscal_year INTEGER PRIMARY KEY,
            expense_millions REAL NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO rental_expenses (fiscal_year, expense_millions) VALUES (?, ?)",
        [
            (2017, 58.8),
            (2018, 84.9),
            (2019, 92.3),  # value needed to answer the question
        ],
    )

    # ---------------------------------------------------------------------
    # 2. Future minimum operating-lease commitments.
    #    Values are disclosed in **thousands** of dollars in the source table.
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE future_minimum_payments (
            fiscal_year TEXT PRIMARY KEY,            -- "2020", "later years", etc.
            operating_leases_thousands INTEGER NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO future_minimum_payments (fiscal_year, operating_leases_thousands) VALUES (?, ?)",
        [
            ("2020", 79789),   # row required to compute 2020 value
            ("2021", 67993),
            ("2022", 40338),
            ("2023", 37673),
            ("2024", 32757),
            ("later years", 190171),
            ("total", 448721),
        ],
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be saved")
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()