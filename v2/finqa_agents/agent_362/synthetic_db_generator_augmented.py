import argparse
import sqlite3
from pathlib import Path

"""Augmented synthetic database generator for the Fleet CNG calculation scenario.

Compared with the simple version, this augmented schema intentionally spreads the
information needed to answer the question across multiple tables and adds extra
(unrelated) data to increase the reasoning complexity for an agent.
"""


def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Core dimension tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS business_line (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fuel_type (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    # ------------------------------------------------------------------
    # Fact / metric tables
    # ------------------------------------------------------------------
    # To make the path longer, we separate vehicle metrics into a
    # key-value style table instead of a wide table.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS vehicle_inventory_metrics (
            business_line_id INTEGER,
            metric_key TEXT NOT NULL,            -- e.g. "vehicle_count", "average_age"
            metric_value REAL NOT NULL,
            PRIMARY KEY (business_line_id, metric_key),
            FOREIGN KEY (business_line_id) REFERENCES business_line(id)
        )
        """
    )

    # Fleet-wide KPIs sit in their own table.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS corporate_fleet_kpis (
            kpi_name TEXT PRIMARY KEY,
            kpi_value REAL NOT NULL
        )
        """
    )

    # Overall fuel mix for the fleet.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fleet_fuel_mix (
            fuel_type_id INTEGER PRIMARY KEY,
            mix_percentage REAL NOT NULL,
            FOREIGN KEY (fuel_type_id) REFERENCES fuel_type(id)
        )
        """
    )

    # A completely unrelated table – noise meant to mislead naive agents.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS facility_maintenance_schedule (
            facility_id INTEGER PRIMARY KEY,
            next_audit_date TEXT,
            supervisor TEXT
        )
        """
    )

    conn.commit()


def populate_reference_data(cur: sqlite3.Cursor):
    # business_line dimension
    business_lines = [
        (1, "residential"),
        (2, "commercial"),
        (3, "industrial"),
        # Irrelevant extra line meant as distractor
        (4, "corporate-services"),
    ]
    cur.executemany("INSERT OR IGNORE INTO business_line (id, name) VALUES (?, ?)", business_lines)

    # fuel_type dimension
    fuel_types = [
        (1, "diesel"),
        (2, "cng"),
        (3, "electric"),
    ]
    cur.executemany("INSERT OR IGNORE INTO fuel_type (id, name) VALUES (?, ?)", fuel_types)


def populate_vehicle_metrics(cur: sqlite3.Cursor):
    # Original scenario numbers
    counts = {
        "residential": (7600, 7),
        "commercial": (4300, 6),
        "industrial": (3600, 9),
    }
    # Insert vehicle_count and average_age metrics row-by-row
    for line_name, (count, age) in counts.items():
        # fetch id
        cur.execute("SELECT id FROM business_line WHERE name = ?", (line_name,))
        business_line_id = cur.fetchone()[0]
        cur.execute(
            "INSERT OR REPLACE INTO vehicle_inventory_metrics (business_line_id, metric_key, metric_value) VALUES (?,?,?)",
            (business_line_id, "vehicle_count", count),
        )
        cur.execute(
            "INSERT OR REPLACE INTO vehicle_inventory_metrics (business_line_id, metric_key, metric_value) VALUES (?,?,?)",
            (business_line_id, "average_age", age),
        )
    # Add distractor metrics for corporate-services line
    cur.execute("SELECT id FROM business_line WHERE name='corporate-services'")
    corp_id = cur.fetchone()[0]
    cur.executemany(
        "INSERT OR REPLACE INTO vehicle_inventory_metrics (business_line_id, metric_key, metric_value) VALUES (?,?,?)",
        [
            (corp_id, "vehicle_count", 12),
            (corp_id, "average_age", 2),
        ],
    )


def populate_fleet_kpis(cur: sqlite3.Cursor):
    # Pre-calculated KPI for the total vehicle count – duplicative but adds variety.
    kpi_rows = [
        ("fleet_total_vehicle_count", 15500),
        ("fleet_avg_vehicle_age", 7.12),  # random number, not strictly needed
        ("dummy_kpi_capex_ratio", 0.273),  # unrelated KPI
    ]
    cur.executemany("INSERT OR REPLACE INTO corporate_fleet_kpis (kpi_name, kpi_value) VALUES (?, ?)", kpi_rows)


def populate_fuel_mix(cur: sqlite3.Cursor):
    # Fuel mix rows – must sum approximately to 100; provide distractors.
    mix_rows = [
        (1, 85.0),  # diesel
        (2, 12.0),  # cng – the target value we need
        (3, 3.0),   # electric
    ]
    cur.executemany("INSERT OR REPLACE INTO fleet_fuel_mix (fuel_type_id, mix_percentage) VALUES (?, ?)", mix_rows)


def populate_noise_tables(cur: sqlite3.Cursor):
    # Populate the unrelated maintenance schedule table with noise.
    schedules = [
        (101, "2024-11-02", "Smith"),
        (102, "2024-12-15", "Johnson"),
        (103, "2025-01-20", "Lee"),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO facility_maintenance_schedule (facility_id, next_audit_date, supervisor) VALUES (?,?,?)",
        schedules,
    )


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    populate_reference_data(cur)
    populate_vehicle_metrics(cur)
    populate_fleet_kpis(cur)
    populate_fuel_mix(cur)
    populate_noise_tables(cur)

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic SQLite DB for fleet CNG scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_tables(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
