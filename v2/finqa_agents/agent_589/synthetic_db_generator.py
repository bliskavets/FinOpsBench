import argparse
import sqlite3
import os

"""
This script builds a **very small** SQLite database that contains exactly the
information necessary to reconstruct the reconciliation of unrecognised tax
benefits for the years 2015-2017 taken from the narrative in the scenario
(description reproduced for context in the README, *not* in the DB itself).

Table: unrecognized_tax_benefit_reconciliation
------------------------------------------------
Columns:
    year        INTEGER  – fiscal year to which the amount relates (e.g. 2015)
    category    TEXT     – line-item description appearing in the roll-forward
    amount      REAL     – the dollar amount (in millions) with its natural sign
                            (negative numbers indicate reductions)

Only the rows that are strictly required for answering the target question
(“What would the ending amount of unrecognized tax benefits for 2015 be without
settlements?”) are inserted.  Values for 2016/2017 are added as benign noise so
that an agent cannot obtain the answer in one trivial lookup.
"""

CATEGORIES_2015 = [
    (2015, "balance_at_jan_1", 384),
    (2015, "additions_current_year", 2),
    (2015, "additions_prior_years", 12),
    (2015, "reductions_prior_years", -7),
    (2015, "foreign_currency_translation", -3),
    (2015, "settlements", -17),
    (2015, "lapse_statute_limitations", -7),
    (2015, "balance_at_dec_31", 364),  # reported amount (with settlements)
]

# A handful of rows for 2016 and 2017 to keep the DB realistic and slightly
# harder for tool-builders.  They are **not** needed for the correct answer.
CATEGORIES_2016 = [
    (2016, "balance_at_jan_1", 364),
    (2016, "additions_current_year", 2),
    (2016, "additions_prior_years", 1),
    (2016, "reductions_prior_years", -1),
    (2016, "foreign_currency_translation", 0),
    (2016, "settlements", -13),
    (2016, "lapse_statute_limitations", -1),
    (2016, "balance_at_dec_31", 352),
]

CATEGORIES_2017 = [
    (2017, "balance_at_jan_1", 352),
    (2017, "additions_current_year", 2),
    (2017, "additions_prior_years", 2),
    (2017, "reductions_prior_years", -5),
    (2017, "foreign_currency_translation", 0),
    (2017, "settlements", 0),
    (2017, "lapse_statute_limitations", -1),
    (2017, "balance_at_dec_31", 348),
]

ALL_ROWS = CATEGORIES_2015 + CATEGORIES_2016 + CATEGORIES_2017


def build_database(path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    with sqlite3.connect(path) as conn:
        cur = conn.cursor()
        # Drop the table if it already exists to keep the generator idempotent.
        cur.execute("DROP TABLE IF EXISTS unrecognized_tax_benefit_reconciliation;")
        # Build schema.
        cur.execute(
            """
            CREATE TABLE unrecognized_tax_benefit_reconciliation (
                year     INTEGER NOT NULL,
                category TEXT    NOT NULL,
                amount   REAL    NOT NULL,
                PRIMARY KEY (year, category)
            );
            """
        )

        # Bulk insert data.
        cur.executemany(
            "INSERT INTO unrecognized_tax_benefit_reconciliation (year, category, amount) VALUES (?,?,?);",
            ALL_ROWS,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination .db file path")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database successfully written to {args.output}")


if __name__ == "__main__":
    main()