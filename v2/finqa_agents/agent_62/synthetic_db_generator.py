import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: Path):
    """Create a minimal SQLite database capturing the purchase-price breakdown for the Sentinelle Medical acquisition."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create table(s)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            target TEXT NOT NULL,
            cash_payment REAL NOT NULL,                -- cash component in thousands
            contingent_consideration REAL NOT NULL,    -- contingent component in thousands
            total_purchase_price REAL NOT NULL         -- total purchase price in thousands
        );
        """
    )

    # 2. Populate with the single relevant acquisition (Sentinelle Medical)
    cur.execute(
        """
        INSERT INTO acquisitions (target, cash_payment, contingent_consideration, total_purchase_price)
        VALUES (?, ?, ?, ?);
        """,
        (
            "Sentinelle Medical",  # target
            84751,                  # cash component in thousands ( $84.751M )
            29500,                  # contingent consideration ( $29.5M )
            114251                  # total purchase price ( $114.251M )
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite file should be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Remove existing DB if it exists to guarantee a fresh build
    if db_path.exists():
        db_path.unlink()

    create_database(db_path)


if __name__ == "__main__":
    main()
