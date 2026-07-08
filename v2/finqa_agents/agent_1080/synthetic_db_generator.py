import argparse
import sqlite3
import os


def generate_database(db_path: str):
    """Create a minimal SQLite database containing impairment charge data."""
    # Remove existing DB if present to start fresh
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create table for impairment charges
    cur.execute(
        """
        CREATE TABLE impairment_charges (
            brand TEXT PRIMARY KEY,
            impairment_charge REAL NOT NULL,
            fair_value REAL
        );
        """
    )

    # Insert rows derived from scenario
    rows = [
        ("progresso", 132.1, 330.0),
        ("food should taste good", 45.1, None),
        ("mountain high", 15.4, None),
        # Optionally include the reported total row so code must discriminate
        ("total", 192.6, 330.0),
    ]
    cur.executemany("INSERT INTO impairment_charges VALUES (?, ?, ?);", rows)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for impairment scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    generate_database(args.output)
