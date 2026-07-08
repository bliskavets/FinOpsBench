import argparse
import os
import sqlite3

"""
Synthetic DB Generator for the scenario
======================================
This script builds a tiny SQLite database that contains just enough
information to compute the change in annual interest expense for 2009
when LIBOR moves by 100 basis points.  The value comes directly from
the scenario text (3.8 million USD). We store it in units of millions
of dollars so that later tools can retrieve it and transform it into
the required answer format (each unit = 10 000 USD).
"""

def build_database(db_path: str) -> None:
    # Remove any existing file so we always start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Table that captures how much the annual interest expense changes
    # given a certain LIBOR move (basis points) for a specific fiscal year.
    cur.execute(
        """
        CREATE TABLE interest_expense_sensitivity (
            year INTEGER,
            libor_move_bp INTEGER,                 -- magnitude of LIBOR shift (basis points)
            expense_change_millions REAL          -- resulting change in annual interest expense (USD, millions)
        );
        """
    )

    # Insert minimal rows: one for 2009 (needed to answer the question)
    # plus one distraction row for 2008.
    cur.executemany(
        "INSERT INTO interest_expense_sensitivity VALUES (?,?,?)",
        [
            (2009, 100, 3.8),   # value explicitly mentioned in the scenario
            (2008, 100, 3.5)    # decoy / additional data
        ]
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for the financial scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Where to create the SQLite database")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()