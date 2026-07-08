import argparse
import os
import sqlite3
from typing import List, Tuple


###############################################################################
# Synthetic database (AUGMENTED version)
# --------------------------------------
# Compared to the minimal database, the augmented version models individual
# ships and their deployments.  The total berth capacity for a given region &
# year must be obtained by *summing* the capacities of all ships that operated
# in that region during the year.  This forces agents to use multiple hops
# (region -> ships -> capacities) to obtain the numbers required by the
# question.
###############################################################################

def _create_tables(cur: sqlite3.Cursor):
    """Create the schema for the augmented finance database."""

    # Regions catalog
    cur.execute("DROP TABLE IF EXISTS regions;")
    cur.execute(
        """
        CREATE TABLE regions (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE
        );
        """,
    )

    # Ships catalog
    cur.execute("DROP TABLE IF EXISTS ships;")
    cur.execute(
        """
        CREATE TABLE ships (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL UNIQUE,
            berth_capacity  INTEGER NOT NULL -- static design capacity of the ship
        );
        """,
    )

    # Deployment association – many-to-many between ships and regions for each
    # calendar year.
    cur.execute("DROP TABLE IF EXISTS ship_deployments;")
    cur.execute(
        """
        CREATE TABLE ship_deployments (
            ship_id     INTEGER NOT NULL,
            region_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            PRIMARY KEY (ship_id, region_id, year),
            FOREIGN KEY (ship_id)  REFERENCES ships(id),
            FOREIGN KEY (region_id) REFERENCES regions(id)
        );
        """,
    )


def _insert_regions(cur: sqlite3.Cursor) -> dict:
    """Insert a predefined set of regions and return a mapping name -> id."""
    region_names = [
        "Europe",
        "North America",
        "Asia / Pacific",
        "Atlantis",  # fictional region to add noise/traps
    ]
    cur.executemany("INSERT INTO regions (name) VALUES (?);", [(n,) for n in region_names])

    cur.execute("SELECT id, name FROM regions;")
    return {name: rid for rid, name in cur.fetchall()}


def _insert_ships(cur: sqlite3.Cursor, ships: List[Tuple[str, int]]) -> dict:
    """Insert ships and return mapping name -> id."""
    cur.executemany("INSERT INTO ships (name, berth_capacity) VALUES (?, ?);", ships)
    cur.execute("SELECT id, name FROM ships;")
    return {name: sid for sid, name in cur.fetchall()}


def _deploy(cur: sqlite3.Cursor, ship_map: dict, region_map: dict, deployments: List[Tuple[str, str, int]]):
    """Insert many deployment rows (ship_name, region_name, year)."""
    rows = [
        (ship_map[s_name], region_map[r_name], year) for s_name, r_name, year in deployments
    ]
    cur.executemany(
        "INSERT INTO ship_deployments (ship_id, region_id, year) VALUES (?, ?, ?);",
        rows,
    )


def populate_data(cur: sqlite3.Cursor):
    """Fill the DB with a richer set of synthetic information."""
    region_map = _insert_regions(cur)

    # Ships across all regions (name, berth_capacity)
    ships = [
        # Europe core fleet (present 2007 & 2011)
        ("EurVoyager", 20000),
        ("EurOdyssey", 25000),
        ("EurHarmony", 18000),
        ("EurExplorer", 22000),
        ("EurSerenity", 15000),
        # Europe new builds between 2007 and 2011
        ("EurMajesty", 30000),
        ("EurLegacy", 25000),
        # North America fleet (noise)
        ("NASplendor", 26000),
        ("NAGlory", 28000),
        ("NAFreedom", 30000),
        # Asia / Pacific fleet (noise)
        ("APSunrise", 15000),
        ("APZenith", 17000),
        # Fictional Atlantis fleet (incomplete data to mislead)
        ("ATMirage", 40000),
    ]
    ship_map = _insert_ships(cur, ships)

    # Define deployments (ship_name, region_name, year)
    deployments = [
        # -------- Europe --------
        # Base fleet active in 2007
        ("EurVoyager", "Europe", 2007),
        ("EurOdyssey", "Europe", 2007),
        ("EurHarmony", "Europe", 2007),
        ("EurExplorer", "Europe", 2007),
        ("EurSerenity", "Europe", 2007),
        # Same ships continue to operate in Europe in 2011
        ("EurVoyager", "Europe", 2011),
        ("EurOdyssey", "Europe", 2011),
        ("EurHarmony", "Europe", 2011),
        ("EurExplorer", "Europe", 2011),
        ("EurSerenity", "Europe", 2011),
        # New builds added by 2011
        ("EurMajesty", "Europe", 2011),
        ("EurLegacy", "Europe", 2011),

        # -------- North America (noise) --------
        ("NASplendor", "North America", 2007),
        ("NAGlory", "North America", 2007),
        ("NAFreedom", "North America", 2011),
        ("NASplendor", "North America", 2011),
        ("NAGlory", "North America", 2011),

        # -------- Asia / Pacific (noise) --------
        ("APSunrise", "Asia / Pacific", 2009),
        ("APZenith", "Asia / Pacific", 2011),

        # -------- Atlantis (trap) --------
        # Only 2007 data – missing 2011 on purpose
        ("ATMirage", "Atlantis", 2007),
    ]
    _deploy(cur, ship_map, region_map, deployments)


###############################################################################
# Entry-point
###############################################################################

def create_augmented_db(db_path: str):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_tables(cur)
    populate_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB for the berth growth scenario.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
