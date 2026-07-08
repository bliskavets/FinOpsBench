import argparse
import sqlite3

# --------------------------------------------------------------------------------------
# Synthetic Database Generator (basic version)
# --------------------------------------------------------------------------------------
# This script builds a *minimal* SQLite database that contains just enough information
# to answer the question:
#     "What is the total MW capacity of the boiling water reactors?"
#
# The database consists of a single table `nuclear_plants` with the following columns:
#     id              INTEGER PRIMARY KEY
#     plant_name      TEXT  – the name of the power plant
#     reactor_type    TEXT  – e.g. "boiling water", "pressurized water"
#     capacity_mw     INTEGER – the net capacity of the unit in MW
# --------------------------------------------------------------------------------------

PLANTS_DATA = [
    # plant_name,            reactor_type,        capacity_mw
    ("pilgrim",              "boiling water",    688),
    ("fitzpatrick",          "boiling water",    838),
    ("indian point 3",       "pressurized water", 1041),
    ("indian point 2",       "pressurized water", 1028),
    ("vermont yankee",       "boiling water",    605),
    ("palisades",            "pressurized water", 811),
]


def build_database(db_path: str):
    # Connect (this will create the file if it does not yet exist)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop the table if it exists so the script can be re-run idempotently
    cur.execute("DROP TABLE IF EXISTS nuclear_plants;")

    # Create schema
    cur.execute(
        """
        CREATE TABLE nuclear_plants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plant_name TEXT NOT NULL,
            reactor_type TEXT NOT NULL,
            capacity_mw INTEGER NOT NULL
        );
        """
    )

    # Insert rows
    cur.executemany(
        "INSERT INTO nuclear_plants (plant_name, reactor_type, capacity_mw) VALUES (?,?,?);",
        PLANTS_DATA,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance database for agent environment")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output sqlite database file")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()