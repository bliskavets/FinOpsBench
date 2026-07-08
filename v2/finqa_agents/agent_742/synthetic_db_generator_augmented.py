import argparse
import sqlite3
from random import randint, uniform, choice

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a richer, more fragmented SQLite database than the minimal version.
The schema mimics a multi-unit organisation where vehicle statistics are
stored per business unit and per fleet line.  Irrelevant tables are added to
mislead naïve agents.

Key facts we must preserve so that the correct answer can still be found (but
only after aggregation across units):
    • Total residential vehicles       = 7 000
    • Total large-container vehicles   = 4 300

Those numbers are distributed across three business units.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Core tables -----------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS business_units (
            unit_id     INTEGER PRIMARY KEY,
            unit_name   TEXT NOT NULL,
            region      TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fleet_lines (
            line_id   INTEGER PRIMARY KEY,
            line_name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fleet_inventory (
            inventory_id   INTEGER PRIMARY KEY,
            unit_id        INTEGER NOT NULL,
            line_id        INTEGER NOT NULL,
            vehicle_count  INTEGER NOT NULL,
            average_age    REAL,
            FOREIGN KEY (unit_id) REFERENCES business_units(unit_id),
            FOREIGN KEY (line_id)  REFERENCES fleet_lines(line_id)
        );
        """
    )

    # Distractor / Irrelevant tables ---------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fuel_type_stats (
            record_id   INTEGER PRIMARY KEY,
            unit_id     INTEGER,
            fuel_type   TEXT,
            percentage  REAL,
            FOREIGN KEY (unit_id) REFERENCES business_units(unit_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS maintenance_logs (
            log_id        INTEGER PRIMARY KEY,
            unit_id       INTEGER,
            line_id       INTEGER,
            maintenance_cost REAL,
            downtime_days   INTEGER,
            FOREIGN KEY (unit_id) REFERENCES business_units(unit_id),
            FOREIGN KEY (line_id) REFERENCES fleet_lines(line_id)
        );
        """
    )

    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert business units -------------------------------------------------
    units = [
        (1, "West Logistics", "West"),
        (2, "East Hauling", "East"),
        (3, "Central Services", "Central"),
    ]
    cur.executemany("INSERT OR REPLACE INTO business_units VALUES (?, ?, ?);", units)

    # Insert fleet lines ----------------------------------------------------
    lines = [
        (1, "residential"),
        (2, "small-container"),
        (3, "large-container"),
        (4, "industrial"),          # noise entry
        (5, "special-projects"),    # noise entry
    ]
    cur.executemany("INSERT OR REPLACE INTO fleet_lines VALUES (?, ?);", lines)

    # Helper dict for quick id lookup
    line_name_to_id = {name: lid for lid, name in lines}

    # Insert fleet inventory -----------------------------------------------
    inventory_rows = [
        # Residential split (total 7000)
        (None, 1, line_name_to_id["residential"], 3000, 7.3),
        (None, 2, line_name_to_id["residential"], 2500, 7.6),
        (None, 3, line_name_to_id["residential"], 1500, 7.8),
        # Large-container split (total 4300)
        (None, 1, line_name_to_id["large-container"], 1500, 8.9),
        (None, 2, line_name_to_id["large-container"], 1200, 8.6),
        (None, 3, line_name_to_id["large-container"], 1600, 8.7),
        # Small-container split (total 4700, same as original)
        (None, 1, line_name_to_id["small-container"], 1700, 7.0),
        (None, 2, line_name_to_id["small-container"], 1400, 6.8),
        (None, 3, line_name_to_id["small-container"], 1600, 7.2),
        # Noise: industrial and special projects (random counts)
        (None, 1, line_name_to_id["industrial"], randint(200, 600), round(uniform(5.0, 9.0), 1)),
        (None, 2, line_name_to_id["industrial"], randint(200, 600), round(uniform(5.0, 9.0), 1)),
        (None, 3, line_name_to_id["industrial"], randint(200, 600), round(uniform(5.0, 9.0), 1)),
        (None, 1, line_name_to_id["special-projects"], randint(50, 150), round(uniform(1.0, 4.0), 1)),
    ]
    cur.executemany(
        """
        INSERT INTO fleet_inventory (inventory_id, unit_id, line_id, vehicle_count, average_age)
        VALUES (?, ?, ?, ?, ?);
        """,
        inventory_rows,
    )

    conn.commit()


def populate_distractor_data(conn: sqlite3.Connection):
    """Fill irrelevant tables with plausible but useless data."""
    cur = conn.cursor()

    # fuel_type_stats -------------------------------------------------------
    fuel_types = ["diesel", "cng", "electric"]
    for unit_id in [1, 2, 3]:
        remaining = 100.0
        for i, fuel in enumerate(fuel_types):
            if i == len(fuel_types) - 1:
                percent = remaining  # ensure sums to 100
            else:
                percent = round(uniform(10, remaining - 10), 1)
                remaining -= percent
            cur.execute(
                "INSERT INTO fuel_type_stats (unit_id, fuel_type, percentage) VALUES (?, ?, ?);",
                (unit_id, fuel, percent),
            )

    # maintenance_logs ------------------------------------------------------
    for _ in range(100):
        unit_id = choice([1, 2, 3])
        line_id = choice([1, 2, 3, 4, 5])
        cost = round(uniform(1000, 20000), 2)
        downtime = randint(1, 14)
        cur.execute(
            "INSERT INTO maintenance_logs (unit_id, line_id, maintenance_cost, downtime_days) VALUES (?, ?, ?, ?);",
            (unit_id, line_id, cost, downtime),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database for fleet statistics.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved."
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_core_data(conn)
        populate_distractor_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
