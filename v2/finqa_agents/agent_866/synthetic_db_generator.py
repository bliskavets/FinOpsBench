import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a tiny finance-focused sqlite database containing information
    required to answer the question about the share of the
    "asset allocation and balanced" sleeve inside total multi-asset AUM for 2014.
    """

    # Ensure fresh file (helpful when script is re-run).
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # A single table capturing component AUM values for various years.
    cur.execute(
        """
        CREATE TABLE multi_asset_values (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            component_name  TEXT NOT NULL,
            year            INTEGER NOT NULL,
            value_millions  INTEGER NOT NULL
        )
        """
    )

    # Insert the minimal set of rows needed + a couple of distractions.
    data = [
        ("asset allocation and balanced", 2014, 183_032),
        ("target date/risk",               2014, 128_611),
        ("fiduciary",                      2014, 66_194),
        ("multi-asset total",              2014, 377_837),  # total row
        # Extra year to make schema look more realistic and add noise
        ("asset allocation and balanced", 2013, 169_604),
        ("multi-asset total",              2013, 341_214),
    ]

    cur.executemany(
        "INSERT INTO multi_asset_values (component_name, year, value_millions) VALUES (?,?,?)",
        data,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance sqlite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()