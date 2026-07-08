import argparse
import sqlite3
from pathlib import Path

"""
This script builds a MINIMAL synthetic SQLite data-base that contains only the
information strictly necessary to answer the question:

    "For the fourth quarter of 2016, what was the total amount spent to
    repurchase shares (in thousands)?"

The total amount has to be derived – it is NOT stored explicitly.  Instead we
store, for every month of the quarter, the number of shares repurchased (in
thousands) together with the average price paid per share.  The consumer of
this database will need to fetch the monthly data and aggregate it to obtain

        total_spent_thousands = Σ(shares_thousands × average_price)

Only three rows (one per month) are inserted; no direct "total" row is stored
in order to force the reasoning step.
"""

DATA = [
    # period,                 shares_purchased_thousands, average_price
    ("2016-10",               2277,                       91.15),
    ("2016-11",               1243,                      103.50),
    ("2016-12",               1449,                      115.65),
]

def create_db(path: Path):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it already exists to make the script idempotent.
    cur.execute("DROP TABLE IF EXISTS share_repurchases_q4_2016")

    cur.execute(
        """
        CREATE TABLE share_repurchases_q4_2016 (
            period TEXT PRIMARY KEY,
            shares_purchased_thousands REAL NOT NULL,
            average_price REAL NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO share_repurchases_q4_2016 VALUES (?,?,?)",
        DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db",
                        help="Path to the sqlite database that will be generated")
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists (useful for CI runners).
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)


if __name__ == "__main__":
    main()
