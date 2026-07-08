import argparse
import sqlite3
from pathlib import Path

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table that stores total amounts for each obligation category (in millions)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligations (
            obligation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT UNIQUE NOT NULL,
            total_amount_mil INTEGER NOT NULL  -- stored in millions
        )
        """
    )

    # Table that stores specific portions of the above obligations that relate to
    # pension & post-retirement benefit plans (again, in millions)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS pension_contributions (
            contribution_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            related_obligation_category TEXT NOT NULL,
            expected_contribution_mil INTEGER NOT NULL,
            FOREIGN KEY (related_obligation_category)
                REFERENCES obligations(category)
        )
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert the obligation totals needed for the task
    cur.execute(
        "INSERT OR IGNORE INTO obligations (category, total_amount_mil) VALUES (?, ?)",
        ("other long-term liabilities", 1496),
    )

    # Insert the pension/post-retirement expected contribution contained within the above obligation
    cur.execute(
        """
        INSERT OR IGNORE INTO pension_contributions (
            year, related_obligation_category, expected_contribution_mil
        ) VALUES (?, ?, ?)
        """,
        (2014, "other long-term liabilities", 62),
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database will be saved.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # ensure we start from a clean slate

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
