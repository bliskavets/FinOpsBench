import argparse
import sqlite3

# Values taken from the scenario table (in millions)
ADJUSTMENTS = [
    ("adjustments related to aoci for afs securities and defined benefit pension and opeb plans", 1474),
    ("add back of basel i deductions", 1780),
]

def create_db(db_path: str):
    """Create a SQLite DB that stores the Basel III capital adjustments needed for the task.

    Args:
        db_path (str): Path where the SQLite database will be saved.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # (Re-)create the table that holds capital adjustments
    cur.execute("DROP TABLE IF EXISTS capital_adjustments")
    cur.execute(
        """
        CREATE TABLE capital_adjustments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount_millions INTEGER NOT NULL
        )
        """
    )

    # Populate the table with the relevant adjustments
    cur.executemany(
        "INSERT INTO capital_adjustments (description, amount_millions) VALUES (?, ?)",
        ADJUSTMENTS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for Basel adjustment question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite database file")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
