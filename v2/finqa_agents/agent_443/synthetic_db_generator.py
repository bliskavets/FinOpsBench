import argparse
import sqlite3
from pathlib import Path

def create_schema(conn: sqlite3.Connection):
    """Create the tables necessary for the task."""
    conn.executescript(
        """
        DROP TABLE IF EXISTS settlements;
        DROP TABLE IF EXISTS settlement_elements;

        CREATE TABLE settlements (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL,
            settlement_date TEXT
        );

        CREATE TABLE settlement_elements (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            settlement_id   INTEGER NOT NULL,
            element_name    TEXT NOT NULL,
            amount_million  REAL NOT NULL,
            FOREIGN KEY (settlement_id) REFERENCES settlements(id)
        );
        """
    )


def populate_data(conn: sqlite3.Connection):
    """Insert the synthetic data that corresponds to the scenario."""
    # Insert the single settlement that appears in the scenario.
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO settlements (name, settlement_date)
            VALUES (?, ?)""",
        (
            "Edwards Lifesciences – Medtronic Transcatheter Valve Settlement",
            "2014-05-01",
        ),
    )
    settlement_id = cur.lastrowid

    # Elements and their amounts (in millions) as described in the scenario table.
    elements = [
        ("past damages", 754.3),
        ("license agreement", 238.0),
        ("covenant not to sue", 77.7),
        ("total", 1070.0),  # Included explicitly to mimic the table even though it can be computed.
    ]

    cur.executemany(
        """INSERT INTO settlement_elements (settlement_id, element_name, amount_million)
            VALUES (?, ?, ?)""",
        [(settlement_id, name, amt) for name, amt in elements],
    )
    conn.commit()


def main(output_path: str):
    # Ensure parent directory exists.
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for the settlement scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be written.")
    args = parser.parse_args()
    main(args.output)
