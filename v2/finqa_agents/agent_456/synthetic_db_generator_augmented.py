import argparse
import os
import sqlite3
from typing import List, Tuple


###############################################################################
# Synthetic (augmented) database generator                                    #
# ----------------------------------------------------------------------------#
# This version creates a more complex schema than the one used in the basic   #
# environment.  The data are broken down by business-line *and* geographical   #
# region, and are stored for multiple fiscal years.  The correct answer is    #
# still embedded in the 2017 aggregates but now requires an extra reasoning   #
# hop (summing across regions) to be recovered.                               #
###############################################################################

DB_DEFAULT_PATH = "synthetic_finance.db"

# --------------------------------------------------------------------------- #
# Helper functions                                                             #
# --------------------------------------------------------------------------- #

def create_schema(conn: sqlite3.Connection) -> None:
    """Create the augmented fleet schema."""
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS business_line (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT    NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS region (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT    NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_year (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fleet_stats (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            business_id   INTEGER NOT NULL,
            region_id     INTEGER NOT NULL,
            year_id       INTEGER NOT NULL,
            vehicle_count INTEGER NOT NULL,
            avg_age       REAL,
            FOREIGN KEY (business_id) REFERENCES business_line(id),
            FOREIGN KEY (region_id)   REFERENCES region(id),
            FOREIGN KEY (year_id)     REFERENCES fiscal_year(id)
        );
        """
    )

    conn.commit()


def insert_reference_data(conn: sqlite3.Connection) -> Tuple[dict, dict, dict]:
    """Insert business-line, region and year reference rows.  Returns mappings."""
    cur = conn.cursor()

    business_lines = [
        "residential",
        "small-container",
        "large-container",
    ]
    regions = ["North", "South", "East", "West"]
    years = [2015, 2016, 2017, 2018]

    cur.executemany(
        "INSERT OR IGNORE INTO business_line (name) VALUES (?);",
        [(bl,) for bl in business_lines],
    )
    cur.executemany(
        "INSERT OR IGNORE INTO region (name) VALUES (?);",
        [(r,) for r in regions],
    )
    cur.executemany(
        "INSERT OR IGNORE INTO fiscal_year (year) VALUES (?);",
        [(y,) for y in years],
    )
    conn.commit()

    # Build id-lookup dictionaries so we can populate the fact table easily.
    cur.execute("SELECT id, name FROM business_line;")
    business_map = {name: _id for _id, name in cur.fetchall()}

    cur.execute("SELECT id, name FROM region;")
    region_map = {name: _id for _id, name in cur.fetchall()}

    cur.execute("SELECT id, year FROM fiscal_year;")
    year_map = {year: _id for _id, year in cur.fetchall()}

    return business_map, region_map, year_map


def allocate_counts(total: int, splits: List[float]) -> List[int]:
    """Utility: allocate *total* across *splits* so that the sum is preserved."""
    raw = [int(total * p) for p in splits[:-1]]
    last_val = total - sum(raw)
    return raw + [last_val]


def populate_fact_table(conn: sqlite3.Connection,
                        business_map: dict,
                        region_map: dict,
                        year_map: dict) -> None:
    """Insert per-region, per-year fleet statistics."""
    cur = conn.cursor()

    # Pre-determined counts for 2017 (these embed the ground-truth numbers).
    counts_2017 = {
        "residential": 7200,
        "small-container": 4600,
        "large-container": 4150,
    }

    # For other years we use plausible but irrelevant figures.
    counts_other_years = {
        2015: {
            "residential": 6800,
            "small-container": 4400,
            "large-container": 4000,
        },
        2016: {
            "residential": 7000,
            "small-container": 4500,
            "large-container": 4050,
        },
        2018: {
            "residential": 7350,
            "small-container": 4700,
            "large-container": 4200,
        },
    }

    # Fixed per-region weightings to keep things deterministic.
    regional_weights = [0.28, 0.26, 0.24, 0.22]  # North, South, East, West

    # Helper to generate rows given the year and its total counts.
    def rows_for_year(year: int, totals: dict) -> List[Tuple[int, int, int, int, float]]:
        rows = []
        for bl, total in totals.items():
            split_counts = allocate_counts(total, regional_weights)
            for region_name, cnt in zip(region_map.keys(), split_counts):
                rows.append(
                    (
                        business_map[bl],
                        region_map[region_name],
                        year_map[year],
                        cnt,
                        None,  # avg_age left NULL – not needed for the task
                    )
                )
        return rows

    # Insert 2017 rows (truth year).
    all_rows: List[Tuple[int, int, int, int, float]] = rows_for_year(2017, counts_2017)

    # Insert other years.
    for yr, totals in counts_other_years.items():
        all_rows.extend(rows_for_year(yr, totals))

    cur.executemany(
        """
        INSERT INTO fleet_stats (
            business_id, region_id, year_id, vehicle_count, avg_age
        ) VALUES (?, ?, ?, ?, ?);
        """,
        all_rows,
    )
    conn.commit()


# --------------------------------------------------------------------------- #
# Entrypoint                                                                   #
# --------------------------------------------------------------------------- #

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Path to the SQLite DB file.")
    args = parser.parse_args()

    # Overwrite any existing database to keep things reproducible.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        business_map, region_map, year_map = insert_reference_data(conn)
        populate_fact_table(conn, business_map, region_map, year_map)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
