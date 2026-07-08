import argparse
import sqlite3

# -----------------------------------------------------------------------------
# Synthetic Database Generator for the basic (non-augmented) environment.
# -----------------------------------------------------------------------------
# This script creates a small SQLite database that contains only the numerical
# facts that are strictly required to compute the answer to the question:
#   "according to line 1 , how much is each individual hep common unit worth?"
#
# The per-unit value can be derived from three figures appearing in the
# narrative:
#   1. Total fair value attributed to all HEP common units  -> 53.5 (million $)
#   2. Total number of HEP common units                     -> 1,373,609 (cnt)
#   3. Book value of properties & equipment                 -> 29.9 (million $)
#
# The required formula (as implemented in the reference plan) is:
#   per_unit_value = (fair_value_million - props_equipment_million) * 1e6 / units
#
# To keep things minimal, we store the three figures in a single table named
# "key_figures" where each row is identified by a human-readable name.
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    """Creates the database schema."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS key_figures (
            figure_name TEXT PRIMARY KEY,
            value       REAL NOT NULL -- stored as raw number (million $ or count)
        );
        """
    )
    conn.commit()


def insert_seed_data(conn: sqlite3.Connection) -> None:
    """Populates the table with the constants extracted from the scenario."""
    data = [
        ("fair_value_million", 53.5),      # $53.5 million (fair value of all units)
        ("units_count",        1_373_609),  # total number of units
        ("props_equipment_million", 29.9), # $29.9 million (properties & equipment)
    ]

    conn.executemany(
        "INSERT OR REPLACE INTO key_figures (figure_name, value) VALUES (?, ?);",
        data,
    )
    conn.commit()


def build_database(db_path: str) -> None:
    """High-level helper that builds the entire database in one call."""
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        insert_seed_data(conn)


# -----------------------------------------------------------------------------
# CLI ENTRY POINT
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_database(args.output)

    print(f"Synthetic database successfully created at: {args.output}")