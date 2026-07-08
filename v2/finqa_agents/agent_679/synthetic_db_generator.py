import argparse
import sqlite3
import os

# -----------------------------------------------------------------------------
# Synthetic database generator for the capital-expenditure scenario.
# -----------------------------------------------------------------------------
# This script builds a minimal SQLite database that contains all the numerical
# data required to compute the answer for the question:
#   "Considering the 2015's capital expenditures on a GAAP basis, what is the
#    percentage of the investments in and advances to unconsolidated affiliates
#    in the total value?"
# -----------------------------------------------------------------------------
# The database is intentionally simple at this stage (pre-augmentation).  It
# carries one table – capital_expenditures – that keeps numeric values by year
# and category.
# -----------------------------------------------------------------------------

CAPEX_DATA = [
    # year, category, value (float; USD millions)
    # Only the rows really needed for the computation are provided.
    (2016, "investments_in_and_advances_to_unconsolidated_affiliates", None),  # no numeric value in source
    (2015, "investments_in_and_advances_to_unconsolidated_affiliates", 4.3),
    (2014, "investments_in_and_advances_to_unconsolidated_affiliates", -2.0),

    (2016, "capital_expenditures_gaap_basis", 1055.8),
    (2015, "capital_expenditures_gaap_basis", 1304.4),
    (2014, "capital_expenditures_gaap_basis", 1360.7),

    # A handful of other categories are inserted to avoid a one-row table and
    # to make the schema look realistic.
    (2016, "additions_to_plant_and_equipment", 1055.8),
    (2015, "additions_to_plant_and_equipment", 1265.6),
    (2014, "additions_to_plant_and_equipment", 1362.7),
]

def build_database(db_path: str):
    # Ensure the folder exists.
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create the table – drop if exists for idempotency during tests.
    cur.execute("DROP TABLE IF EXISTS capital_expenditures;")
    cur.execute(
        """
        CREATE TABLE capital_expenditures (
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            value REAL,
            PRIMARY KEY (year, category)
        );
        """
    )

    # Insert rows.
    cur.executemany(
        "INSERT INTO capital_expenditures (year, category, value) VALUES (?, ?, ?);",
        CAPEX_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic finance database generated at {args.output}")


if __name__ == "__main__":
    main()
