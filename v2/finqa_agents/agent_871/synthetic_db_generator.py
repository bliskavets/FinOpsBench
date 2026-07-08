import argparse
import sqlite3
from datetime import date


def create_db(db_path: str):
    """Create a minimal synthetic database containing share repurchase data that is
    sufficient to answer the task question.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists so the script is idempotent
    cur.execute("DROP TABLE IF EXISTS share_repurchases")

    # A single table is enough for the basic version of the environment
    cur.execute(
        """
        CREATE TABLE share_repurchases (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            period_label     TEXT NOT NULL,   -- human-readable label for the fiscal period
            period_start     DATE NOT NULL,
            period_end       DATE NOT NULL,
            shares_purchased INTEGER NOT NULL,
            average_price    REAL            -- average price paid per share (not needed for the task but realistic)
        );
        """
    )

    # Insert the three fiscal months that constitute the quarter ended 31-Dec-2016.
    rows = [
        (
            "2016-09-26→2016-10-30",  # label mirrors the wording from the disclosure
            "2016-09-26",
            "2016-10-30",
            1_294_018,
            235.56,
        ),
        (
            "2016-10-31→2016-11-27",
            "2016-10-31",
            "2016-11-27",
            712_100,
            254.42,
        ),
        (
            "2016-11-28→2016-12-31",
            "2016-11-28",
            "2016-12-31",
            1_281_651,
            259.81,
        ),
    ]

    cur.executemany(
        """
        INSERT INTO share_repurchases (
            period_label, period_start, period_end, shares_purchased, average_price
        ) VALUES (?,?,?,?,?);
        """,
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic SQLite database for the share-repurchase scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()