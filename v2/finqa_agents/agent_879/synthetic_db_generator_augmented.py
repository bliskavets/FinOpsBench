import argparse
import os
import sqlite3
from datetime import datetime

# ---------------------------------------------------------------------------
# Augmented Synthetic Finance DB Generator
# ---------------------------------------------------------------------------
# The goal of this augmented generator is to create a significantly more
# realistic (and therefore more complex) schema around the simple "doors" KPI
# that the question is ultimately concerned with.  Instead of a single flat
# table, we now model:
#   • A region hierarchy (continents → sub-regions / countries)
#   • A snapshot table that stores door counts per (sub-)region and date
#   • Some additional, distracting tables that are *not* required to answer the
#     target question but make the DB harder to navigate for an agent that
#     tries to explore it blindly.
# ---------------------------------------------------------------------------

###############################################################################
# Helper Functions
###############################################################################

def _remove_if_exists(path: str):
    if os.path.exists(path):
        os.remove(path)

###############################################################################
# Data to be inserted – all numbers are deterministic so evaluation is stable
###############################################################################

AS_OF_DATE_2014 = "2014-03-29"  # The fiscal year-end referenced in the scenario
AS_OF_DATE_2013 = "2013-03-30"  # A decoy snapshot that is *not* relevant

# Region hierarchy definition (parent -> children)
REGIONS_HIERARCHY = {
    "World": [
        "Americas",
        "Europe",
        "Asia",
        # Extra regions that do *not* appear in the narrative (noise)
        "Middle East",
        "Africa",
    ],
    # Children for Americas
    "Americas": ["United States", "Canada", "Latin America"],
    # Children for Europe
    "Europe": ["Western Europe", "Eastern Europe", "United Kingdom", "Nordics"],
    # Children for Asia
    "Asia": ["Japan", "China", "Australia", "Philippines", "Thailand"],
    # No children for the leaf nodes; they implicitly map to an empty list
}

# Door counts for the *leaf* regions (bottom of the hierarchy) on 29-Mar-2014
LEAF_DOOR_COUNTS_2014 = {
    # Americas leaves
    "United States": 5000,
    "Canada": 600,
    "Latin America": 859,
    # Europe leaves
    "Western Europe": 2000,
    "Eastern Europe": 1000,
    "United Kingdom": 800,
    "Nordics": 700,
    # Asia leaves
    "Japan": 50,
    "China": 40,
    "Australia": 20,
    "Philippines": 10,
    "Thailand": 10,
    # Noise regions (Middle East & Africa)
    "Middle East": 0,
    "Africa": 0,
}

# For the 2013 snapshot we simply generate slightly different numbers so that
# an agent cannot reuse them directly.
LEAF_DOOR_COUNTS_2013 = {leaf: max(0, cnt - (idx % 7) * 3)
                         for idx, (leaf, cnt) in enumerate(LEAF_DOOR_COUNTS_2014.items())}

###############################################################################
# Database creation
###############################################################################

def create_database(db_path: str):
    _remove_if_exists(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1) regions table – stores the hierarchy (self-referencing parent_id)
    cur.execute(
        """
        CREATE TABLE regions (
            region_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            parent_id   INTEGER,
            FOREIGN KEY(parent_id) REFERENCES regions(region_id)
        );
        """
    )

    # 2) doors_snapshot – factual KPI table (doors per region / date)
    cur.execute(
        """
        CREATE TABLE doors_snapshot (
            snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id    INTEGER NOT NULL,
            doors        INTEGER NOT NULL,
            as_of_date   TEXT NOT NULL,
            FOREIGN KEY(region_id) REFERENCES regions(region_id)
        );
        """
    )

    # 3) (Noise) table: sales_by_channel – *irrelevant* to the target query
    cur.execute(
        """
        CREATE TABLE sales_by_channel (
            sale_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id   INTEGER NOT NULL,
            channel     TEXT NOT NULL,
            amount_usd  REAL NOT NULL,
            fiscal_year TEXT NOT NULL,
            FOREIGN KEY(region_id) REFERENCES regions(region_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert region hierarchy recursively and keep a lookup of IDs
    # ------------------------------------------------------------------
    region_id_lookup = {}

    def _insert_region(name: str, parent_name: str | None):
        parent_id = region_id_lookup.get(parent_name)
        cur.execute(
            "INSERT INTO regions (name, parent_id) VALUES (?, ?);",
            (name, parent_id),
        )
        region_id_lookup[name] = cur.lastrowid

    # First insert the root explicitly
    _insert_region("World", None)

    # Breadth-first insertion to guarantee parents exist before children
    queue = ["World"]
    while queue:
        parent = queue.pop(0)
        children = REGIONS_HIERARCHY.get(parent, [])
        for child in children:
            _insert_region(child, parent)
            queue.append(child)

    # ------------------------------------------------------------------
    # Insert the KPI snapshots (two dates)
    # ------------------------------------------------------------------
    def _insert_snapshot(date_str: str, leaf_counts: dict[str, int]):
        for leaf, cnt in leaf_counts.items():
            region_id = region_id_lookup[leaf]
            cur.execute(
                "INSERT INTO doors_snapshot (region_id, doors, as_of_date) VALUES (?,?,?);",
                (region_id, cnt, date_str),
            )

    _insert_snapshot(AS_OF_DATE_2014, LEAF_DOOR_COUNTS_2014)
    _insert_snapshot(AS_OF_DATE_2013, LEAF_DOOR_COUNTS_2013)

    # ------------------------------------------------------------------
    # Pre-compute & cache *aggregated* region totals (e.g., Asia, Europe, etc.)
    # so that agents have the choice between rolling-up themselves *or* using
    # the cached aggregates.  This dual presence introduces additional paths
    # (and confusion!) while still allowing the correct one.
    # ------------------------------------------------------------------
    def _rollup(date_str: str):
        """Aggregate leaf counts up the hierarchy and insert them as rows."""
        # For each non-leaf region we calculate the sum of its descendants.
        for region, region_id in region_id_lookup.items():
            # Skip leaf regions – those already have rows.
            if region in LEAF_DOOR_COUNTS_2014:
                continue
            # Compute sum via SQL: all descendants that have a snapshot for date.
            cur.execute(
                """
                WITH RECURSIVE descendants(id) AS (
                    SELECT region_id FROM regions WHERE region_id = ?
                    UNION ALL
                    SELECT r.region_id FROM regions r
                    JOIN descendants d ON r.parent_id = d.id
                )
                SELECT SUM(ds.doors)
                FROM doors_snapshot ds
                JOIN descendants d ON ds.region_id = d.id
                WHERE ds.as_of_date = ?;
                """,
                (region_id, date_str),
            )
            total = cur.fetchone()[0] or 0
            # Insert the aggregate row
            cur.execute(
                "INSERT INTO doors_snapshot (region_id, doors, as_of_date) VALUES (?,?,?);",
                (region_id, total, date_str),
            )

    _rollup(AS_OF_DATE_2014)
    _rollup(AS_OF_DATE_2013)

    # ------------------------------------------------------------------
    # Insert noise into the sales_by_channel table (irrelevant)
    # ------------------------------------------------------------------
    sample_channels = ["wholesale", "retail", "e-commerce"]
    for region_name in LEAF_DOOR_COUNTS_2014.keys():
        for fy in ("2014", "2013"):
            # Insert a single fake sales row per channel
            for channel in sample_channels:
                conn.execute(
                    "INSERT INTO sales_by_channel (region_id, channel, amount_usd, fiscal_year) VALUES (?,?,?,?);",
                    (
                        region_id_lookup[region_name],
                        channel,
                        100000.0,  # arbitrary constant – noise
                        fy,
                    ),
                )

    # Finalize DB
    conn.commit()
    conn.close()

###############################################################################
# CLI Entrypoint
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Augmented synthetic finance DB generator – creates a more "
                    "complex sqlite database containing wholesale door counts "
                    "and additional noise tables.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"[synthetic_db_generator_augmented] Database generated at {args.output}")


if __name__ == "__main__":
    main()
