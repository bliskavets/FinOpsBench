import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: str):
    """Create a minimal SQLite database that contains the operating lease
    commitments table required to answer the question.
    """
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it already exists (useful for regeneration)
    cur.execute("DROP TABLE IF EXISTS operating_lease_commitments")

    # Create the table
    cur.execute(
        """
        CREATE TABLE operating_lease_commitments (
            year TEXT PRIMARY KEY,
            amount REAL  -- stored in millions, consistent with the scenario
        )
        """
    )

    # Insert the synthetic data (in millions)
    data = [
        ("2017", 142.0),
        ("2018", 135.0),
        ("2019", 125.0),
        ("2020", 120.0),
        ("2021", 112.0),
        ("thereafter", 404.0),
        ("total", 1038.0),
    ]

    cur.executemany(
        "INSERT INTO operating_lease_commitments (year, amount) VALUES (?, ?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a synthetic financial database for operating lease commitments."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the generated SQLite database.",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
