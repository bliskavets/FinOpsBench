import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Augmented synthetic-database generator
# -----------------------------------------------------------------------------
# Compared with the minimal version, this schema decomposes data into multiple
# tables (regions, commodities, production_volumes) and adds a variety of
# distraction rows/columns so that tool trajectories become multi-hop and less
# trivial.  The bug in the previous revision (wrong _get_id signature / column
# inference) has been fixed in this version.
# -----------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection) -> None:
    """Create tables: regions, commodities, production_volumes."""
    cur = conn.cursor()

    # regions table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS regions (
            region_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            country TEXT NOT NULL,
            onshore_offshore TEXT NOT NULL CHECK(onshore_offshore IN ('onshore','offshore','mixed'))
        );
        """
    )

    # commodities table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commodities (
            commodity_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            unit TEXT NOT NULL
        );
        """
    )

    # production volumes table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS production_volumes (
            production_id INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id INTEGER NOT NULL,
            commodity_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            volume REAL NOT NULL,
            UNIQUE(region_id, commodity_id, fiscal_year),
            FOREIGN KEY(region_id) REFERENCES regions(region_id),
            FOREIGN KEY(commodity_id) REFERENCES commodities(commodity_id)
        );
        """
    )

    # helper indexes
    cur.execute("CREATE INDEX IF NOT EXISTS idx_prod_region_year ON production_volumes(region_id, fiscal_year);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_prod_comm_year ON production_volumes(commodity_id, fiscal_year);")

    conn.commit()


def populate_reference_tables(conn: sqlite3.Connection) -> None:
    """Insert core region & commodity reference data."""
    regions: List[Tuple[str, str, str]] = [
        ("u.s. onshore", "USA", "onshore"),
        ("u.s. offshore", "USA", "offshore"),
        ("canada", "Canada", "onshore"),
        ("mexico", "Mexico", "onshore"),
        ("north america onshore", "Multi-Country", "mixed"),
        # decoys
        ("brazil deepwater", "Brazil", "offshore"),
        ("angola block 17", "Angola", "offshore"),
    ]

    commodities: List[Tuple[str, str]] = [
        ("oil", "MMBbls"),
        ("gas", "Bcf"),
        ("ngls", "MMBbls"),
        ("helium", "MMcf"),  # decoy commodity
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO regions(name, country, onshore_offshore) VALUES (?,?,?);",
        regions,
    )
    cur.executemany(
        "INSERT OR IGNORE INTO commodities(name, unit) VALUES (?,?);",
        commodities,
    )
    conn.commit()


# -----------------------------------------------------------------------------
# Helper utilities
# -----------------------------------------------------------------------------

def _get_id(conn: sqlite3.Connection, table: str, name_value: str) -> int:
    """Return the primary-key id for `name_value` in `table` (case-insensitive)."""
    if table not in {"regions", "commodities"}:
        raise ValueError("_get_id supports only 'regions' or 'commodities'.")

    id_column = "region_id" if table == "regions" else "commodity_id"

    cur = conn.execute(
        f"SELECT {id_column} FROM {table} WHERE lower(name) = lower(?) LIMIT 1;",
        (name_value,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Name '{name_value}' not found in table '{table}'.")
    return int(row[0])


def populate_production_data(conn: sqlite3.Connection) -> None:
    """Insert production data for FY2011 plus distraction rows."""

    def insert(region: str, commodity: str, volume: float, fiscal_year: int = 2011):
        region_id = _get_id(conn, "regions", region)
        commodity_id = _get_id(conn, "commodities", commodity)
        conn.execute(
            """
            INSERT OR REPLACE INTO production_volumes(region_id, commodity_id, fiscal_year, volume)
            VALUES (?,?,?,?);
            """,
            (region_id, commodity_id, fiscal_year, volume),
        )

    # Core 2011 gas volumes (required for the answer)
    insert("u.s. onshore", "gas", 736)
    insert("canada", "gas", 199)
    insert("north america onshore", "gas", 935)

    # Oil & NGLs (same regions, same year)
    insert("u.s. onshore", "oil", 17)
    insert("u.s. onshore", "ngls", 34)
    insert("canada", "oil", 28)
    insert("canada", "ngls", 3)
    insert("north america onshore", "oil", 45)
    insert("north america onshore", "ngls", 37)

    # Distraction: other regions / commodities
    insert("u.s. offshore", "gas", 50)
    insert("mexico", "gas", 120)
    insert("brazil deepwater", "gas", 80)
    insert("angola block 17", "gas", 60)
    insert("u.s. onshore", "helium", 5)
    insert("canada", "helium", 2)

    # Historical data (2010) – irrelevant to final answer
    insert("u.s. onshore", "gas", 700, fiscal_year=2010)
    insert("north america onshore", "gas", 900, fiscal_year=2010)

    conn.commit()


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/saved.",
    )
    args = parser.parse_args()

    # Ensure parent directories exist
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_reference_tables(conn)
        populate_production_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
