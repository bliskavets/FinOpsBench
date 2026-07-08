import argparse
import sqlite3

"""
This script builds a minimal SQLite database that is sufficient to answer the
question:
    "In 2011 what was the percent of the total contractual obligations for
    long-term debt that was due in less than 1 year?"

We only need one table – contractual_obligations – containing the 2011 figures
for long-term debt.  Extra columns are included so the same schema can later be
extended (for the augmented version) without migration pain.
"""

def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create table -----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS contractual_obligations (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year        INTEGER NOT NULL,
            category           TEXT    NOT NULL,
            total              REAL    NOT NULL,
            less_than_1_year   REAL    NOT NULL,
            one_to_three_years REAL    NOT NULL,
            four_to_five_years REAL    NOT NULL,
            over_five_years    REAL    NOT NULL
        );
        """
    )

    # Remove any existing row for cleanliness (idempotent generator)
    cur.execute(
        "DELETE FROM contractual_obligations WHERE fiscal_year = 2011 AND category = ?",
        ("long-term debt",),
    )

    # Insert the values taken from the scenario's table (figures are in millions)
    cur.execute(
        """
        INSERT INTO contractual_obligations (
            fiscal_year, category,
            total, less_than_1_year, one_to_three_years, four_to_five_years, over_five_years
        ) VALUES (?, ?, ?, ?, ?, ?, ?);
        """,
        (
            2011,
            "long-term debt",
            9276.0,
            1973.0,
            1169.0,
            1944.0,
            4190.0,
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    build_db(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
