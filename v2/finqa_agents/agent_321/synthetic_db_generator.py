import argparse
import sqlite3
from pathlib import Path

"""
Synthetic database generator (basic version).
This script creates a minimal SQLite database that contains only the data
needed to answer the question:
    "What was the ratio of the increase in the operating profit for m&fc to pt&ts?"

Database design (minimal):

1. business_units
   - id            INTEGER PRIMARY KEY
   - name          TEXT UNIQUE NOT NULL

2. profit_changes
   - id            INTEGER PRIMARY KEY
   - business_unit_id INTEGER NOT NULL        -- FK → business_units.id
   - year          INTEGER                    -- not critical for the query
   - amount_million REAL NOT NULL             -- positive for increase / negative for decrease
   - metric        TEXT                       -- e.g. 'operating_profit'
   - description   TEXT                       -- optional free-form text

Only the rows strictly necessary to derive the answer are inserted, but a few
extra (distractor) rows are also added so that an agent cannot trivially
select the first row in each table.
"""

BUSINESS_UNITS = [
    "M&FC",          # Missiles & Fire Control
    "PT&TS",         # Platform, Training & Technical Services
    "MS2",           # Maritime Systems & Sensors (distractor)
    "S&DMs",         # Strategic & Defensive Missile systems (distractor)
]

# (business_unit_name, year, amount in millions, metric, description)
PROFIT_CHANGES = [
    ("M&FC", 2005, 80.0, "operating_profit", "Increase driven by fire control and air defense programs"),
    ("PT&TS", 2005, 10.0, "operating_profit", "Increase due to simulation and training programs"),
    # Distractor rows ---------------------------------------------------------
    ("MS2",  2005, 50.0, "operating_profit", "Increase from surface systems programs"),
    ("S&DMs", 2005, 26.0, "operating_profit", "Increase from fleet ballistic missile and missile defense"),
    ("M&FC", 2004, 30.0, "operating_profit", "Prior-year change – not needed for the task"),
]


def create_db(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Create tables
    # ---------------------------------------------------------------------
    cur.execute("""
        CREATE TABLE IF NOT EXISTS business_units (
            id     INTEGER PRIMARY KEY,
            name   TEXT UNIQUE NOT NULL
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS profit_changes (
            id                INTEGER PRIMARY KEY,
            business_unit_id  INTEGER NOT NULL,
            year              INTEGER,
            amount_million    REAL NOT NULL,
            metric            TEXT,
            description       TEXT,
            FOREIGN KEY(business_unit_id) REFERENCES business_units(id)
        );
    """)

    # ---------------------------------------------------------------------
    # Insert data
    # ---------------------------------------------------------------------
    # Insert business units and collect their generated IDs
    unit_id_map = {}
    for unit in BUSINESS_UNITS:
        cur.execute("INSERT OR IGNORE INTO business_units(name) VALUES (?)", (unit,))
        cur.execute("SELECT id FROM business_units WHERE name = ?", (unit,))
        unit_id_map[unit] = cur.fetchone()[0]

    # Insert profit change rows
    for unit, year, amount, metric, desc in PROFIT_CHANGES:
        cur.execute(
            """
            INSERT INTO profit_changes(business_unit_id, year, amount_million, metric, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            (unit_id_map[unit], year, amount, metric, desc),
        )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser("Synthetic DB generator (basic version)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()
