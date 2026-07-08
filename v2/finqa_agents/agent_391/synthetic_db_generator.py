import argparse
import sqlite3
import os

"""
Synthetic Database Generator for the PPG discontinued glass segment scenario
----------------------------------------------------------------------------
This script builds a **minimal** SQLite database that contains the historical
figures required to compute the operating income return on sales for the
discontinued glass segment.  The agent (later in the pipeline) will interact
with this database only through the abstracted tools that will be provided in
`tools.py` / `tools_augmented.py`.

Schema
------
Table: glass_segment_financials
    year INTEGER PRIMARY KEY                      -- Fiscal year
    net_sales REAL                                -- Net sales ($ in millions)
    income_from_operations REAL                   -- Income from operations ($ in millions)
    net_gains_on_divestitures REAL                -- Net gains on divestitures of businesses ($ in millions)
    income_tax_expense REAL                       -- Income tax expense ($ in millions)
    income_from_discontinued_ops_net_of_tax REAL  -- Income from discontinued operations, net of tax ($ in millions)

Only the three rows (2016-2018) that appear in the disclosure are inserted,
but the table is extensible for future augmentation steps.
"""

def create_database(path: str):
    # Remove existing DB if present to guarantee idempotency when regeneration happens
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE glass_segment_financials (
            year INTEGER PRIMARY KEY,
            net_sales REAL,
            income_from_operations REAL,
            net_gains_on_divestitures REAL,
            income_tax_expense REAL,
            income_from_discontinued_ops_net_of_tax REAL
        );
        """
    )

    # Insert rows taken from the scenario's table
    financial_rows = [
        # year, net_sales, income_from_operations, net_gains, tax_exp, income_disc
        (2018, 2014, 21,    None, 5,   16),
        (2017, 217,  30,    343,  140, 233),
        (2016, 908,  111,   421,  202, 330),
    ]

    cur.executemany(
        """
        INSERT INTO glass_segment_financials (
            year,
            net_sales,
            income_from_operations,
            net_gains_on_divestitures,
            income_tax_expense,
            income_from_discontinued_ops_net_of_tax
        )
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        financial_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database for the PPG scenario.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
