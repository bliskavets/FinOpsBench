import argparse
import sqlite3
import os

"""
This script generates a synthetic SQLite database that contains
just enough financial information to answer the question:
    "What is the percentage change in the balance of gross liability for
     unrecognized tax benefits from 2016 to 2017?"

Schema (minimal, yet extensible):
    Table: unrecognized_tax_benefits
        year                        INTEGER  PRIMARY KEY
        balance_end_of_year_mil     REAL     -- balance at end of year (in millions)
        -- The following columns are **not** required for the current
        -- question, but they are included to keep the data set realistic
        -- and to let future, harder questions rely on them if needed.
        additions_current_year_mil  REAL
        additions_prior_years_mil   REAL
        reductions_prior_years_mil  REAL
        reductions_sol_mil          REAL     -- statute of limitations
        settlements_mil             REAL
        acquisitions_assumed_mil    REAL
        fx_translation_mil          REAL

Only three rows (2015-2017) are populated. The crucial numbers are:
    2017 : 61.5
    2016 : 75.9
    2015 : 74.6  (included for completeness)
"""

def build_database(db_path: str):
    # Ensure folder exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists (repeatability)
    cur.execute("DROP TABLE IF EXISTS unrecognized_tax_benefits")

    # Create table
    cur.execute(
        """
        CREATE TABLE unrecognized_tax_benefits (
            year INTEGER PRIMARY KEY,
            balance_end_of_year_mil REAL,
            additions_current_year_mil REAL,
            additions_prior_years_mil REAL,
            reductions_prior_years_mil REAL,
            reductions_sol_mil REAL,
            settlements_mil REAL,
            acquisitions_assumed_mil REAL,
            fx_translation_mil REAL
        )
        """
    )

    # Insert synthetic data (values not relevant to the answer are filled with plausible dummies)
    data_rows = [
        # year, balance, additions_current, additions_prior, reductions_prior, reductions_sol, settlements, acquisitions, fx_translation
        (2015, 74.6, 5.8, 0.9, -8.8, -1.6, -4.2, 8.0, -4.2),
        (2016, 75.9, 8.8, 2.1, -1.0, -5.5, -2.0, 0.0, -1.1),
        (2017, 61.5, 3.2, None, -4.9, -14.0, -10.8, 10.0, 2.1),
    ]

    cur.executemany(
        """INSERT INTO unrecognized_tax_benefits VALUES (?,?,?,?,?,?,?,?,?)""",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for the unrecognized tax benefits scenario")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()