import argparse
import os
import sqlite3
from datetime import date

"""
synthetic_db_generator_augmented.py
-----------------------------------
Builds a richer / noisier SQLite database that still contains the
necessary facts to answer the question but now spreads them across
several tables and adds plenty of distracting information.

Schema (all FK relations are ON DELETE CASCADE for convenience):

1. assets
   - asset_id      INTEGER PRIMARY KEY
   - asset_name    TEXT NOT NULL UNIQUE
   - category      TEXT                     -- e.g. 'technology', 'customer', ...

2. asset_valuations
   - valuation_id  INTEGER PRIMARY KEY
   - asset_id      INTEGER NOT NULL REFERENCES assets(asset_id)
   - valuation_date TEXT NOT NULL           -- ISO YYYY-MM-DD
   - fair_value_thousands REAL NOT NULL     -- value in *thousands* USD

   The latest valuation_date for a given asset should be used when
   computing amortisation.  Older historical valuations are inserted to
   act as distractors.

3. asset_useful_life
   - asset_id      INTEGER NOT NULL REFERENCES assets(asset_id) PRIMARY KEY
   - useful_life_years REAL NOT NULL        -- straight-line useful life (years)
   - method        TEXT                     -- e.g. 'straight-line', 'SYD', etc.

4. divisions  (irrelevant to the correct answer but makes DB larger)
   - division_id   INTEGER PRIMARY KEY
   - name          TEXT UNIQUE

5. asset_division_map  (irrelevant to the correct answer)
   - asset_id      INTEGER REFERENCES assets(asset_id)
   - division_id   INTEGER REFERENCES divisions(division_id)
   - percentage    REAL                      -- allocation percentage of FV
   PRIMARY KEY (asset_id, division_id)

The only information required to answer the question is:
  - latest fair_value_thousands for asset 'acquired technology' -> 457000
  - useful_life_years for that asset -> 5
Everything else is noise.
"""


###############################################################
# Helper functions
###############################################################

def _make_dir(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def build_augmented_db(db_path: str):
    _make_dir(db_path)

    # Regenerate each time so the script is idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys (SQLite off by default)
    cur.execute("PRAGMA foreign_keys = ON;")

    ############################
    # Create tables
    ############################

    cur.execute(
        """
        CREATE TABLE assets (
            asset_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_name  TEXT NOT NULL UNIQUE,
            category    TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE asset_valuations (
            valuation_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id          INTEGER NOT NULL REFERENCES assets(asset_id) ON DELETE CASCADE,
            valuation_date    TEXT NOT NULL,
            fair_value_thousands REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE asset_useful_life (
            asset_id           INTEGER PRIMARY KEY REFERENCES assets(asset_id) ON DELETE CASCADE,
            useful_life_years  REAL NOT NULL,
            method             TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE divisions (
            division_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE asset_division_map (
            asset_id     INTEGER REFERENCES assets(asset_id) ON DELETE CASCADE,
            division_id  INTEGER REFERENCES divisions(division_id) ON DELETE CASCADE,
            percentage   REAL,
            PRIMARY KEY (asset_id, division_id)
        );
        """
    )

    ###############################################################
    # Insert master data — assets
    ###############################################################

    assets = [
        ("customer-related intangible assets", "customer"),
        ("acquired technology", "technology"),
        ("trademarks and trade names", "brand"),
        ("covenants-not-to-compete", "contract"),
        ("patents", "technology"),
        ("software licenses", "technology"),
    ]

    cur.executemany("INSERT INTO assets (asset_name, category) VALUES (?, ?);", assets)

    # Fetch generated IDs for convenience
    cur.execute("SELECT asset_id, asset_name FROM assets;")
    id_lookup = {name: aid for aid, name in cur.fetchall()}

    ###############################################################
    # Insert valuations (some historical noise + latest)
    ###############################################################

    valuations = [
        # Historical older valuations (distractors)
        (id_lookup["acquired technology"], "2014-05-31", 410000.0),
        (id_lookup["acquired technology"], "2015-05-31", 430000.0),
        # Latest — the one that should be used
        (id_lookup["acquired technology"], "2016-05-31", 457000.0),

        # Other assets
        (id_lookup["customer-related intangible assets"], "2016-05-31", 977400.0),
        (id_lookup["trademarks and trade names"], "2016-05-31", 176000.0),
        (id_lookup["covenants-not-to-compete"], "2016-05-31", 28640.0),
        (id_lookup["patents"], "2016-05-31", 125000.0),
        (id_lookup["software licenses"], "2016-05-31", 88000.0),
    ]

    cur.executemany(
        """
        INSERT INTO asset_valuations (asset_id, valuation_date, fair_value_thousands)
        VALUES (?, ?, ?);
        """,
        valuations,
    )

    ###############################################################
    # Insert useful life info (again with some noise)
    ###############################################################

    useful_lives = [
        (id_lookup["acquired technology"], 5.0, "straight-line"),
        (id_lookup["customer-related intangible assets"], 11.0, "straight-line"),
        (id_lookup["trademarks and trade names"], 7.0, "straight-line"),
        (id_lookup["covenants-not-to-compete"], 3.0, "straight-line"),
        (id_lookup["patents"], 15.0, "straight-line"),
        (id_lookup["software licenses"], 4.0, "straight-line"),
    ]

    cur.executemany(
        """
        INSERT INTO asset_useful_life (asset_id, useful_life_years, method)
        VALUES (?, ?, ?);
        """,
        useful_lives,
    )

    ###############################################################
    # Divisions & mapping (pure noise)
    ###############################################################

    divisions = [
        ("North America",),
        ("Europe",),
        ("Asia-Pacific",),
    ]
    cur.executemany("INSERT INTO divisions (name) VALUES (?);", divisions)

    cur.execute("SELECT division_id, name FROM divisions;")
    div_lookup = {name: did for did, name in cur.fetchall()}

    mapping = [
        # Allocate acquired technology across divisions just for confusion
        (id_lookup["acquired technology"], div_lookup["North America"], 0.5),
        (id_lookup["acquired technology"], div_lookup["Europe"], 0.3),
        (id_lookup["acquired technology"], div_lookup["Asia-Pacific"], 0.2),

        # Some random mappings
        (id_lookup["customer-related intangible assets"], div_lookup["North America"], 1.0),
        (id_lookup["trademarks and trade names"], div_lookup["Europe"], 1.0),
    ]

    cur.executemany(
        "INSERT INTO asset_division_map (asset_id, division_id, percentage) VALUES (?, ?, ?);",
        mapping,
    )

    conn.commit()
    conn.close()


###############################################################
# CLI
###############################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the generated SQLite database.",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
