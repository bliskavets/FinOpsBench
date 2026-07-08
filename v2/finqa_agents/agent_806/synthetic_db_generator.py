import argparse
import sqlite3

"""
Synthetic Database Generator for the severance-expense scenario.
Creates a minimal sqlite database that contains the yearly expense
figures required to compute the percentage decrease between 2015 and
2016 for severance and other benefits.
"""

def create_schema(cur):
    # A single table is sufficient for the base environment.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS severance_expenses (
            fiscal_year   INTEGER PRIMARY KEY,
            expense       REAL        -- expense recognised for severance & other benefits in that year
        );
        """
    )


def populate_data(cur):
    # Insert the factual numbers extracted from the scenario.
    # Adding 2014 as a distractor row – not required to answer the task but
    # useful for basic realism.
    data = [
        (2014, 12.7),   # not needed for the question but gives context
        (2015, 207.7),  # fiscal year 2015 recognised expense
        (2016, 33.9),   # fiscal year 2016 recognised expense
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO severance_expenses (fiscal_year, expense) VALUES (?, ?);",
        data,
    )


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create synthetic finance database for severance-expense scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated sqlite database will be stored.",
    )
    args = parser.parse_args()

    main(args.output)
