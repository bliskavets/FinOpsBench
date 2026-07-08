import argparse
import sqlite3
from pathlib import Path

"""
This script generates a minimal synthetic SQLite database that contains exactly
those data points required to answer the sample question:
"What is the difference between the weighted-average useful lives of software
 and other intangible assets in the Transportation and Construction Solutions
 segment, in years?"

Schema
------
segments
    id              INTEGER PRIMARY KEY
    name            TEXT UNIQUE NOT NULL

intangible_useful_lives
    id              INTEGER PRIMARY KEY
    segment_id      INTEGER            -- FK → segments.id
    asset_type      TEXT               -- e.g. "software", "other intangible assets"
    useful_life     INTEGER            -- weighted-average useful life in years

The table is populated with the three rows that appear in the source markdown
(table in the scenario description).  Additional rows can easily be added later
(e.g. in the *augmented* generator) to increase problem complexity.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            id     INTEGER PRIMARY KEY,
            name   TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS intangible_useful_lives (
            id           INTEGER PRIMARY KEY,
            segment_id   INTEGER NOT NULL,
            asset_type   TEXT NOT NULL,
            useful_life  INTEGER NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    # Core data taken from the markdown table in the scenario description
    data = {
        "Engineered Products and Solutions": {
            "software": 5,
            "other intangible assets": 33,
        },
        "Global Rolled Products": {
            "software": 5,
            "other intangible assets": 9,
        },
        "Transportation and Construction Solutions": {
            "software": 5,
            "other intangible assets": 16,
        },
    }

    cur = conn.cursor()
    for segment_name, assets in data.items():
        # Insert segment and capture its ID
        cur.execute(
            "INSERT OR IGNORE INTO segments (name) VALUES (?)",
            (segment_name,)
        )
        cur.execute("SELECT id FROM segments WHERE name = ?", (segment_name,))
        segment_id = cur.fetchone()[0]

        for asset_type, life in assets.items():
            cur.execute(
                """
                INSERT INTO intangible_useful_lives (segment_id, asset_type, useful_life)
                VALUES (?, ?, ?)
                """,
                (segment_id, asset_type, life),
            )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create.")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Ensure a clean build each time

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
        print(f"Synthetic database created at {db_path.absolute()}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
