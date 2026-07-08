import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: str):
    """Create the synthetic finance database and populate it with data relevant to the task."""
    # Ensure parent directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists to allow re-generation
    cur.execute("DROP TABLE IF EXISTS equity_investments")

    # Create a minimal table sufficient for the current question
    cur.execute(
        """
        CREATE TABLE equity_investments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            cost_basis REAL NOT NULL,
            fair_value REAL NOT NULL,
            unrealized_gain_net_of_tax REAL NOT NULL
        )
        """
    )

    # Populate with the three rows from the scenario description (values in millions)
    rows = [
        (
            "bm&fbovespa s.a .",
            262.9,  # cost_basis
            690.6,  # fair_value
            271.4,  # unrealized_gain_net_of_tax
        ),
        (
            "bolsa mexicana de valores s.a.b . de c.v .",
            17.3,
            29.3,
            7.6,
        ),
        (
            "imarex asa",
            2014.0,  # cost basis appears garbled in the source but kept for consistency
            1.8,
            1.1,
        ),
    ]

    cur.executemany(
        """
        INSERT INTO equity_investments (name, cost_basis, fair_value, unrealized_gain_net_of_tax)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()