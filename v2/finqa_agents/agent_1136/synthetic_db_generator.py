import argparse
import sqlite3
import os


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for currency translation question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the sqlite database to create")
    args = parser.parse_args()

    # (Re)create database file
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # Simple, task-focused schema
    cur.execute(
        """
        CREATE TABLE currency_translation (
            year INTEGER PRIMARY KEY,
            translation_adjustment INTEGER,   -- foreign currency translation adjustments
            income_tax_effect     INTEGER    -- income tax effect relating to translation adjustments for undistributed earnings
        )
        """
    )

    # Populate with just enough rows to answer the question
    data_rows = [
        (2011,  5156,  -2208),   # year in question – translation adj. > |tax effect|
        (2010, -4144,   1136),
        (2009, 17343,  -6272),
    ]
    cur.executemany("INSERT INTO currency_translation VALUES (?,?,?)", data_rows)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
