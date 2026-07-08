import argparse
import sqlite3
from pathlib import Path

"""
This script builds a minimal synthetic SQLite database that contains exactly
those data items that are necessary to answer the question:
    "in 2016 what is the anticipated percentage increase in the aircraft fuel expense"

The reasoning requires two factual inputs:
1. The actual aircraft fuel expense for the year 2015 (in millions of USD).
2. The forecasted **incremental** aircraft-fuel cost for 2016 that corresponds
   to a 1-cent-per-gallon price increase (also in millions of USD).

With those two numbers an agent can compute:
      percent_increase = (incremental_cost_2016 / fuel_expense_2015) * 100

Database schema
---------------
We purposefully organise the data into two separate tables so that an agent
must perform at least one join / two-hop reasoning step to obtain the final
answer.

1. fuel_expense
   • year                 INTEGER  PRIMARY KEY
   • gallons              INTEGER  -- not strictly needed but makes the row realistic
   • avg_price_per_gallon REAL
   • fuel_expense_musd    REAL     -- expense in millions of USD

2. forecast_sensitivity
   • year              INTEGER
   • scenario          TEXT       -- human-readable description
   • units             TEXT       -- e.g. "1 cent/gal"
   • impact_musd       REAL       -- incremental cost in millions
   PRIMARY KEY (year, scenario)

Only the records required for the computation are inserted; more noise will
be added later in the augmented generator.
"""

def build_database(db_path: Path):
    con = sqlite3.connect(db_path)
    cur = con.cursor()

    # Drop tables if they exist for idempotency during repeated runs
    cur.execute("DROP TABLE IF EXISTS fuel_expense;")
    cur.execute("DROP TABLE IF EXISTS forecast_sensitivity;")

    # --- Create tables ----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE fuel_expense(
            year                 INTEGER PRIMARY KEY,
            gallons              INTEGER,
            avg_price_per_gallon REAL,
            fuel_expense_musd    REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE forecast_sensitivity(
            year        INTEGER,
            scenario    TEXT,
            units       TEXT,
            impact_musd REAL,
            PRIMARY KEY (year, scenario)
        );
        """
    )

    # --- Insert data ------------------------------------------------------
    # Numbers come directly from the scenario description / table snippet.
    cur.executemany(
        "INSERT INTO fuel_expense VALUES (?,?,?,?);",
        [
            # year, gallons (in millions), avg price, expense (in millions USD)
            (2015, 3611, 1.72, 6226.0),
            (2014, 3644, 2.91, 10592.0),
        ],
    )

    # Forecasted incremental cost for 2016 – 1 cent/gal increase => +$44M
    cur.execute(
        "INSERT INTO forecast_sensitivity VALUES (?,?,?,?);",
        (2016, "One-cent price increase", "1 cent/gal", 44.0),
    )

    con.commit()
    con.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite DB file")
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)
    print(f"Synthetic finance database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
