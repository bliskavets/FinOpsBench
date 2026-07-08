import argparse
import sqlite3

"""
This script generates a synthetic SQLite database that contains the **minimum**
set of information required to answer the question:

    "If the remaining commitment for the private-equity fund was to be paid in
    2019, what would be the total commitment for 2019?"

The answer can be derived from two separate pieces of data that live in two
independent tables:

1. The 2019 subtotal of all contractual obligations (found in the financial
   statement’s table under the row labelled "total").  In the real filing this
   value equals 1,023 (in millions).
2. The outstanding \$42 million commitment that still needs to be funded for
   the private-equity investment programme.

When the remaining commitment is assumed to be paid in 2019, the revised 2019
commitment becomes 1,023 + 42 = 1,065.

The schema is intentionally limited to the fields that participate in this
computation so that tool design (next steps) can focus on higher-level
abstractions rather than direct SQL manipulation.
"""

CONTRACTUAL_OBLIGATIONS_SCHEMA = """
CREATE TABLE IF NOT EXISTS contractual_obligations (
    category TEXT PRIMARY KEY,
    year_2019 INTEGER NOT NULL,
    year_2020_2021 INTEGER,
    year_2022_2023 INTEGER,
    thereafter INTEGER,
    total INTEGER
);
"""

PRIVATE_EQUITY_COMMITMENTS_SCHEMA = """
CREATE TABLE IF NOT EXISTS private_equity_commitments (
    id INTEGER PRIMARY KEY,
    total_commitment INTEGER NOT NULL,      -- total commitment authorised (in millions)
    funded_to_date INTEGER NOT NULL,        -- cash already funded (in millions)
    remaining_commitment INTEGER NOT NULL   -- cash still outstanding (in millions)
);
"""


def populate_contractual_obligations(cur):
    """Insert the contractual-obligation figures for each category."""
    data = [
        ("long_term_debt_incl_interest", 508, 1287, 3257, 8167, 13219),
        ("operating_leases",              167,  244,  159,  119,   689),
        ("data_acquisition",              289,  467,  135,    4,   895),
        ("purchase_obligations",           17,   22,   15,    8,    62),
        ("commitments_to_affiliates",    2014, 2014, 2014, 2014,  2014),
        ("benefit_obligations",            25,   27,   29,   81,   162),
        ("uncertain_income_tax_positions", 17, 2014, 2014, 2014,    17),
        # Aggregate row that sums the 2019 column to 1,023 (in millions).
        ("total",                         1023, 2047, 3595, 8379, 15044)
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO contractual_obligations VALUES (?, ?, ?, ?, ?, ?);",
        data,
    )


def populate_private_equity_commitments(cur):
    """Insert the single private-equity commitment record."""
    # total_commitment = 120, funded_to_date = 78, remaining_commitment = 42 (all in millions)
    cur.execute(
        "INSERT OR REPLACE INTO private_equity_commitments (id, total_commitment, funded_to_date, remaining_commitment) "
        "VALUES (1, 120, 78, 42);"
    )


def main(output_path: str):
    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(CONTRACTUAL_OBLIGATIONS_SCHEMA)
    cur.execute(PRIVATE_EQUITY_COMMITMENTS_SCHEMA)

    # Populate tables
    populate_contractual_obligations(cur)
    populate_private_equity_commitments(cur)

    conn.commit()
    conn.close()
    print(f"Synthetic database created at: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored.")
    args = parser.parse_args()
    main(args.output)
