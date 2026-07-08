import argparse
import sqlite3
from pathlib import Path

def create_database(db_path: Path):
    """Creates the SQLite database and populates it with synthetic data
    needed to answer the question.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create the minimal table that contains information about the
    #    long-term incentive plan grants. We keep the schema simple for
    #    the initial (non-augmented) environment.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS long_term_incentive_grants (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            quarter         INTEGER NOT NULL,
            units_granted   INTEGER NOT NULL
        );
        """
    )

    # 2. Populate the table with the three relevant rows as described in the
    #    scenario. These are the only rows strictly required for answering the
    #    question at this stage.
    grant_rows = [
        (2012, 1, 100_000),  # first quarter 2012
        (2011, 1, 92_500),   # first quarter 2011
        (2010, 1, 80_500),   # first quarter 2010
    ]

    cur.executemany(
        "INSERT INTO long_term_incentive_grants (year, quarter, units_granted) VALUES (?, ?, ?);",
        grant_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_database(db_path)


if __name__ == "__main__":
    main()