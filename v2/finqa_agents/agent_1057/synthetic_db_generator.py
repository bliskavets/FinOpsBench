import argparse
import sqlite3
from datetime import date

def create_synthetic_finance_db(db_path: str):
    """Create a minimal SQLite database with the information required to answer
    the doors-by-geography question for the wholesale segment.

    The database contains a single table:
        wholesale_doors (
            id INTEGER PRIMARY KEY,
            geography TEXT NOT NULL,
            doors INTEGER NOT NULL,
            as_of DATE NOT NULL
        )

    Only the rows relevant to the scenario (Americas, Europe, Asia) are
    inserted for the date 2016-04-02. Additional dates / geographies can be
    added later when the environment is augmented.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Recreate table if it already exists to guarantee idempotency.
    cur.execute("DROP TABLE IF EXISTS wholesale_doors;")
    cur.execute(
        """
        CREATE TABLE wholesale_doors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            geography TEXT NOT NULL,
            doors INTEGER NOT NULL,
            as_of DATE NOT NULL
        );
        """
    )

    # Data taken from the scenario description (as of April 2, 2016)
    data = [
        ("the americas (a)", 7741, "2016-04-02"),
        ("europe (b)",         5625, "2016-04-02"),
        ("asia (c)",            136, "2016-04-02"),
    ]

    cur.executemany(
        "INSERT INTO wholesale_doors (geography, doors, as_of) VALUES (?, ?, ?);",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_synthetic_finance_db(args.output)


if __name__ == "__main__":
    main()
