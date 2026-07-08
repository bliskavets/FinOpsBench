import argparse
import sqlite3

# Default data representing junior subordinated debt amounts (in millions of dollars)
JUNIOR_SUBORDINATED_DEBT_DATA = [
    # (year, amount_in_millions)
    (2007, 23756),
    (2008, 24060),
]

def create_database(db_path: str):
    """Create the SQLite database containing the minimal data required to answer the question."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Re-create the table every time to keep the generator idempotent
    cur.execute("DROP TABLE IF EXISTS junior_subordinated_debt")

    cur.execute(
        """
        CREATE TABLE junior_subordinated_debt (
            year INTEGER PRIMARY KEY,
            amount_million INTEGER NOT NULL
        )
        """
    )

    cur.executemany(
        "INSERT INTO junior_subordinated_debt (year, amount_million) VALUES (?, ?)",
        JUNIOR_SUBORDINATED_DEBT_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic DB generator for junior subordinated debt scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
