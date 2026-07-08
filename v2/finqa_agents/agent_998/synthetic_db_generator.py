import argparse
import sqlite3

"""
This script generates a tiny SQLite database that contains the **minimum**
information required to answer the question:
    "As of December 31-2002 what was the percent of the total future minimum
    rental receipts due in 2004?"

Only one table – `future_rental_receipts` – is created.  Each row stores a
`year_label` (TEXT) and the corresponding `amount_thousand_usd` (INTEGER) which
matches the numbers appearing in the disclosure (already in thousands of
U.S.-dollars).
"""

data_rows = [
    ("2003", 459188),
    ("2004", 439959),
    ("2005", 409670),
    ("2006", 363010),
    ("2007", 303085),
    ("thereafter", 1102597),
    ("total", 3077509),
]

def build_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    # Drop the table if it exists so the generator is idempotent
    cur.execute("DROP TABLE IF EXISTS future_rental_receipts")

    cur.execute(
        """
        CREATE TABLE future_rental_receipts (
            year_label TEXT PRIMARY KEY,
            amount_thousand_usd INTEGER NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO future_rental_receipts (year_label, amount_thousand_usd) VALUES (?, ?)",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic sqlite database for finance QA task",
    )
    parser.add_argument("--output", default="synthetic_finance.db")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
