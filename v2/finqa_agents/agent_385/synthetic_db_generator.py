import sqlite3
import argparse
import os

"""
This script generates a tiny SQLite database that models the portion of the
financial disclosure necessary to compute the percentage change in gross
unrecognized tax benefits from the beginning of fiscal-year 2011 to its end.

The resulting file is intentionally minimal for now; it will be augmented in a
later step.  It creates a single table, `unrecognized_tax_benefits`, whose rows
correspond to the individual line items that appear in the reconciliation
presented in the statement note.

Columns
-------
id               : INTEGER   – surrogate primary key
period_label     : TEXT      – human-readable label of the fiscal period end
category         : TEXT      – the line-item description (opening balance,
                                increases, decreases, closing balance, …)
amount_thousands : INTEGER   – amount disclosed (in thousands of USD)

Only the data that are essential for answering the question are strictly
required (opening balance and closing balance for FY-2011), but a handful of
additional rows mirroring the footnote are also inserted to make the dataset
look more realistic and to act as potential distractors for an agent.
"""

def generate_db(path: str) -> None:
    # Ensure the directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    # Remove existing DB if any to start clean
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    c = conn.cursor()

    # Create the table
    c.execute(
        """
        CREATE TABLE unrecognized_tax_benefits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_label TEXT NOT NULL,
            category TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    # Data derived from the disclosure (amounts are already in thousands)
    rows = [
        ("FY2011 Opening (1-Oct-2010)", "opening_balance", 19900),
        ("FY2011 Increase – prior years", "increase_prior_years", 935),
        ("FY2011 Increase – current year", "increase_current_year", 11334),
        ("FY2011 Decrease – settlements", "decrease_settlements", -2014),
        ("FY2011 Decrease – statute lapse", "decrease_statute_lapse", 33),  # presented as (33) in disclosure
        ("FY2011 Closing (30-Sep-2011)", "closing_balance", 32136),

        # Additional distractor rows for other fiscal years (not needed for the
        # immediate question but useful to make the environment slightly more
        # complex):
        ("FY2010 Opening (1-Oct-2009)", "opening_balance", 15000),
        ("FY2010 Closing (30-Sep-2010)", "closing_balance", 19900),
    ]

    c.executemany(
        "INSERT INTO unrecognized_tax_benefits (period_label, category, amount_thousands) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
