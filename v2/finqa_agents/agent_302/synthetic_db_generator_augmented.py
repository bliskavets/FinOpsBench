import argparse
import os
import sqlite3
from datetime import datetime


###############################################################################
# Synthetic DB — Augmented version                                            #
#                                                                              #
# The "augmented" database is intentionally more complex than the initial      #
# version.  Instead of a single flat table, it models a small geographical     #
# hierarchy (continents → regions → sub-regions) and stores door statistics     #
# per (sub-)region, channel, and date.                                         #
#                                                                              #
# This design enables multi-hop reasoning paths, while still keeping the       #
# ground-truth data intact.  Numerous decoy rows/dimensions are added so that  #
# naïve agents may take wrong paths.                                           #
###############################################################################

def create_database(db_path: str):
    # Delete any existing DB so that generation is idempotent.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema
    # ---------------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE continents (
            id          INTEGER PRIMARY KEY,
            name        TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE regions (
            id                 INTEGER PRIMARY KEY,
            name               TEXT NOT NULL,
            continent_id       INTEGER NOT NULL,
            parent_region_id   INTEGER,              -- NULL = top level within continent
            UNIQUE(name, continent_id),
            FOREIGN KEY (continent_id)     REFERENCES continents(id),
            FOREIGN KEY (parent_region_id) REFERENCES regions(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE door_statistics (
            id          INTEGER PRIMARY KEY,
            region_id   INTEGER NOT NULL,
            channel     TEXT NOT NULL,             -- e.g., 'wholesale', 'retail', 'factory'
            doors       INTEGER NOT NULL,
            as_of_date  TEXT NOT NULL,
            FOREIGN KEY (region_id) REFERENCES regions(id)
        );
        """
    )

    # Miscellaneous stated metrics (so that tools can fetch official totals
    # rather than re-aggregating and dealing with rounding).
    cur.execute(
        """
        CREATE TABLE stated_metrics (
            metric      TEXT NOT NULL,
            value       INTEGER NOT NULL,
            as_of_date  TEXT NOT NULL,
            PRIMARY KEY (metric, as_of_date)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate continents
    # ------------------------------------------------------------------

    continents = [
        (1, "Americas"),
        (2, "Europe"),
        (3, "Asia"),
        (4, "Africa"),     # purely distractor
        (5, "Oceania"),    # distractor
    ]
    cur.executemany("INSERT INTO continents (id, name) VALUES (?, ?);", continents)

    # ------------------------------------------------------------------
    # Populate regions & sub-regions
    # ------------------------------------------------------------------

    # Manually assign IDs so we can reference them easily later on.
    regions = [
        # id, name, continent_id, parent_region_id
        (101, "The Americas",   1, None),
        (102, "United States",  1, 101),
        (103, "Canada",         1, 101),
        (104, "Latin America",  1, 101),

        (201, "Europe",         2, None),    # kept flat for demonstration

        (301, "Asia",           3, None),
        (302, "Japan",          3, 301),     # sub-regions that act as decoys
        (303, "China",          3, 301),

        # Extra, irrelevant regions
        (401, "Middle East",    3, None),
        (501, "Africa",         4, None),
    ]
    cur.executemany(
        "INSERT INTO regions (id, name, continent_id, parent_region_id) VALUES (?, ?, ?, ?);",
        regions,
    )

    # ------------------------------------------------------------------
    # Populate door statistics (primary and decoy rows)
    # ------------------------------------------------------------------

    # Ground-truth wholesale data for 2014-03-29 (matches narrative)
    door_rows = [
        # region_id, channel, doors, as_of_date
        (101, "wholesale", 6459, "2014-03-29"),  # aggregated Americas (kept for convenience)
        (102, "wholesale", 5000, "2014-03-29"),  # U.S.
        (103, "wholesale",  600, "2014-03-29"),  # Canada
        (104, "wholesale",  859, "2014-03-29"),  # Latin America

        (201, "wholesale", 4864, "2014-03-29"),  # Europe

        (301, "wholesale",  130, "2014-03-29"),  # Asia aggregate
        (302, "wholesale",   70, "2014-03-29"),  # Japan – part of Asia (decoy break-down)
        (303, "wholesale",   60, "2014-03-29"),  # China – rest of Asia

        # Other channels for same date (noise)
        (101, "retail",       900, "2014-03-29"),
        (201, "retail",      1200, "2014-03-29"),

        # Historical wholesale data for prior year (noise)
        (101, "wholesale", 6200, "2013-03-30"),
        (201, "wholesale", 4700, "2013-03-30"),
        (301, "wholesale",  110, "2013-03-30"),
    ]
    cur.executemany(
        "INSERT INTO door_statistics (region_id, channel, doors, as_of_date) VALUES (?, ?, ?, ?);",
        door_rows,
    )

    # ------------------------------------------------------------------
    # Populate stated metrics
    # ------------------------------------------------------------------
    stated_metrics = [
        ("total_wholesale_doors", 11453, "2014-03-29"),
        ("total_wholesale_doors", 11010, "2013-03-30"),  # noise
    ]
    cur.executemany(
        "INSERT INTO stated_metrics (metric, value, as_of_date) VALUES (?, ?, ?);",
        stated_metrics,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic SQLite DB for wholesale-doors example."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"[Augmented] Synthetic database created at {args.output}")