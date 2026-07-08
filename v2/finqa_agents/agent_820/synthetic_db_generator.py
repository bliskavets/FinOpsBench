import argparse
import sqlite3
import pathlib

"""
Synthetic Database Generator for the financial contractual obligations scenario.
This script builds a minimal SQLite database that contains exactly the
information required to answer the question:
    "What percent of total contractual obligations is due to long-term debt (including interest)?"

Schema
------
Table: contractual_obligations
    category                TEXT PRIMARY KEY
    amount_due_total_mil    REAL      -- dollar amount, already converted to millions
    less_than_1_year_mil    REAL
    one_to_three_years_mil  REAL
    three_to_five_years_mil REAL
    more_than_five_years_mil REAL

Only four rows are inserted (the same rows that appeared in the source
markdown table):
    1. long-term debt (including interest)
    2. operating leases
    3. purchase obligations
    4. total

All figures are taken from the scenario text and expressed in millions of
U.S. dollars.
"""

def build_database(db_path: pathlib.Path) -> None:
    # Connect (this will create the file if it does not exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Re-create table to ensure deterministic contents when the script is
    # executed multiple times.
    cur.execute("DROP TABLE IF EXISTS contractual_obligations")

    cur.execute(
        """
        CREATE TABLE contractual_obligations (
            category TEXT PRIMARY KEY,
            amount_due_total_mil REAL,
            less_than_1_year_mil REAL,
            one_to_three_years_mil REAL,
            three_to_five_years_mil REAL,
            more_than_five_years_mil REAL
        )
        """
    )

    # Insert the rows as they appeared in the original markdown table.  All
    # dollar signs are stripped; numbers are expressed directly as floats.
    data_rows = [
        (
            "long-term debt (including interest)",
            5342.0,
            428.0,
            1434.0,
            966.0,
            2514.0,
        ),
        (
            "operating leases",
            536.0,
            171.0,
            206.0,
            80.0,
            79.0,
        ),
        (
            "purchase obligations",
            746.0,
            655.0,
            71.0,
            14.0,
            6.0,
        ),
        (
            "total",
            6624.0,
            1254.0,
            1711.0,
            1060.0,
            2599.0,
        ),
    ]

    cur.executemany(
        """
        INSERT INTO contractual_obligations (
            category,
            amount_due_total_mil,
            less_than_1_year_mil,
            one_to_three_years_mil,
            three_to_five_years_mil,
            more_than_five_years_mil
        ) VALUES (?, ?, ?, ?, ?, ?)
        """,
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved.",
    )
    args = parser.parse_args()

    db_path = pathlib.Path(args.output)
    # Ensure parent directory exists
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)
    print(f"Synthetic database created at: {db_path}")


if __name__ == "__main__":
    main()
