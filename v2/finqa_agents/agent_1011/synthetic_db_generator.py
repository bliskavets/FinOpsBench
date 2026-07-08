import argparse
import sqlite3

"""
This script generates a **minimal** synthetic SQLite database that contains
all numeric information needed to answer the question:
"What portion of the total future minimum lease payments for Entergy Louisiana
is used for interest?"

The percentages are derived from two numbers appearing in the scenario:
    • total future minimum lease payments  – 472,429 (in thousands)
    • amount representing interest         – 209,895 (in thousands)

For future-proofing we also include the yearly rows, although they are not
required for the final calculation.
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Single table to keep the numbers
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS entergy_lease_payments (
            category TEXT PRIMARY KEY,
            amount_thousands INTEGER
        )
        """
    )

    rows = [
        ("2004", 31739),
        ("2005", 14554),
        ("2006", 18262),
        ("2007", 18754),
        ("2008", 22606),
        ("years thereafter", 366514),
        ("total", 472429),
        ("interest", 209895),
        ("present_value", 262534),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO entergy_lease_payments (category, amount_thousands) VALUES (?,?)",
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
