import sqlite3
import argparse
from pathlib import Path

def create_db(db_path: str):
    """Create a minimal synthetic finance database containing share-repurchase information.

    The database purposefully contains only the information that is required to
    compute the average share price of stock repurchased as of a certain date.
    """
    # Ensure parent directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it already exists to guarantee idempotency
    cur.execute("DROP TABLE IF EXISTS repurchase_summary;")

    # Create the table storing cumulative repurchase data (amounts expressed in millions)
    cur.execute(
        """
        CREATE TABLE repurchase_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL,     -- ISO date e.g., 2010-10-30
            total_shares_mil REAL NOT NULL, -- cumulative shares repurchased (in millions)
            total_spent_mil REAL NOT NULL   -- cumulative dollars spent (in millions)
        );
        """
    )

    # Insert the key data point we need for the task
    cur.execute(
        """
        INSERT INTO repurchase_summary (report_date, total_shares_mil, total_spent_mil)
        VALUES (?, ?, ?);
        """,
        ("2010-10-30", 116.0, 3948.2),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser("Synthetic finance DB generator")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
