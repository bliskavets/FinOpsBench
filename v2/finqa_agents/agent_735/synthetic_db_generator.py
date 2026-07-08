import argparse
import sqlite3
from pathlib import Path


def create_database(db_path: Path):
    """Create a SQLite database that holds the allowance activity figures taken from
    the scenario.  Only the information needed for the current question is
    stored, but the schema is already a bit wider to be expandable later on.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if it exists so that the generator is idempotent
    cur.execute("DROP TABLE IF EXISTS allowance_activity")

    cur.execute(
        """
        CREATE TABLE allowance_activity (
            fiscal_year TEXT PRIMARY KEY,
            beginning_balance INTEGER,
            charged_to_costs INTEGER,
            deductions INTEGER,
            ending_balance INTEGER
        )
        """
    )

    # Populate the table with the data extracted from the scenario
    data = [
        ("2006", 46, 17, -11, 52),  # september 30 2006
        ("2005", 47, 8, -9, 46),   # september 24 2005
        ("2004", 49, 3, -5, 47),   # september 25 2004
    ]

    cur.executemany(
        """
        INSERT INTO allowance_activity (
            fiscal_year,
            beginning_balance,
            charged_to_costs,
            deductions,
            ending_balance
        ) VALUES (?, ?, ?, ?, ?)
        """,
        data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for allowance question")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    output_path = Path(args.output)
    # Ensure parent directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    create_database(output_path)
