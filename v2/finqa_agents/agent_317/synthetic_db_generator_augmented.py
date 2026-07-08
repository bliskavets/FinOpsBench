import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds a *richer* SQLite database than the minimal version used in
`synthetic_db_generator.py`.  The goal is to introduce additional tables,
columns and rows that are **irrelevant** for answering the sample question yet
plausible in a finance / accounting context.  The true answer remains
accessible – but through a slightly longer reasoning chain that now requires
linking **three** tables (segments → asset_types → useful_life_metrics).

Schema
======
segments
    id          INTEGER PRIMARY KEY
    name        TEXT UNIQUE NOT NULL

asset_types
    id          INTEGER PRIMARY KEY
    name        TEXT UNIQUE NOT NULL   -- e.g. "software"

useful_life_metrics
    id              INTEGER PRIMARY KEY
    segment_id      INTEGER NOT NULL   -- FK → segments.id
    asset_type_id   INTEGER NOT NULL   -- FK → asset_types.id
    metric_name     TEXT NOT NULL      -- e.g. "weighted_average", "median", ...
    metric_value    INTEGER NOT NULL   -- life-time in **years**

Several *decoy* metric_names and asset_types are inserted so that an agent must
identify the correct combination ("weighted_average" metric for the requested
asset_type).
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_types (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS useful_life_metrics (
            id              INTEGER PRIMARY KEY,
            segment_id      INTEGER NOT NULL,
            asset_type_id   INTEGER NOT NULL,
            metric_name     TEXT NOT NULL,
            metric_value    INTEGER NOT NULL,
            FOREIGN KEY (segment_id)    REFERENCES segments(id),
            FOREIGN KEY (asset_type_id) REFERENCES asset_types(id)
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Data population
# ---------------------------------------------------------------------------

CORE_SEGMENT_VALUES = {
    #  true values pulled from the markdown table in the scenario description
    "Engineered Products and Solutions": {
        "software": 5,
        "other intangible assets": 33,
    },
    "Global Rolled Products": {
        "software": 5,
        "other intangible assets": 9,
    },
    "Transportation and Construction Solutions": {
        "software": 5,
        "other intangible assets": 16,  # <- THIS VALUE IS NEEDED TO ANSWER
    },
}

# Additional (distractor) segments to make the DB noisier
ADDITIONAL_SEGMENTS = [
    "Digital & Analytics",
    "Industrial Solutions",
    "Aerospace Components",
]

# Additional (distractor) asset types
EXTRA_ASSET_TYPES = [
    "licences",
    "trademarks",
    "customer relationships",
]

# Metrics to generate for *each* (segment, asset_type) pair
METRIC_NAMES = [
    "weighted_average",   # <-- only this metric is relevant
    "median",
    "maximum",
]


def _insert_and_get_id(cur: sqlite3.Cursor, table: str, name: str) -> int:
    cur.execute(f"INSERT OR IGNORE INTO {table} (name) VALUES (?)", (name,))
    cur.execute(f"SELECT id FROM {table} WHERE name = ?", (name,))
    return cur.fetchone()[0]


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. Insert *all* segments
    for seg_name in list(CORE_SEGMENT_VALUES.keys()) + ADDITIONAL_SEGMENTS:
        _insert_and_get_id(cur, "segments", seg_name)

    # 2. Insert *all* asset types
    asset_type_names = set()
    for seg in CORE_SEGMENT_VALUES.values():
        asset_type_names.update(seg.keys())
    asset_type_names.update(EXTRA_ASSET_TYPES)

    for atype in asset_type_names:
        _insert_and_get_id(cur, "asset_types", atype)

    # 3. Insert metrics rows
    # ------------------------------------------------------------------
    # First – the *core* rows that encode the ground-truth answer.
    for seg_name, assets in CORE_SEGMENT_VALUES.items():
        seg_id = _insert_and_get_id(cur, "segments", seg_name)
        for asset_type, w_avg_years in assets.items():
            atype_id = _insert_and_get_id(cur, "asset_types", asset_type)
            # Insert the *weighted_average* metric with the real value.
            cur.execute(
                """
                INSERT INTO useful_life_metrics
                      (segment_id, asset_type_id, metric_name, metric_value)
                VALUES (?, ?, ?, ?)
                """,
                (seg_id, atype_id, "weighted_average", w_avg_years),
            )
            # Insert extra (decoy) metrics with random-ish values.
            for metric_name in ("median", "maximum"):
                cur.execute(
                    """
                    INSERT INTO useful_life_metrics
                          (segment_id, asset_type_id, metric_name, metric_value)
                    VALUES (?, ?, ?, ?)
                    """,
                    (seg_id, atype_id, metric_name, w_avg_years + random.randint(0, 10)),
                )

    # ------------------------------------------------------------------
    # Second – Populate *distractor* rows for extra asset types / segments.
    for seg_name in ADDITIONAL_SEGMENTS:
        seg_id = _insert_and_get_id(cur, "segments", seg_name)
        for asset_type in EXTRA_ASSET_TYPES + ["software", "other intangible assets"]:
            atype_id = _insert_and_get_id(cur, "asset_types", asset_type)
            base_val = random.randint(3, 40)
            for metric_name in METRIC_NAMES:
                cur.execute(
                    """
                    INSERT INTO useful_life_metrics
                          (segment_id, asset_type_id, metric_name, metric_value)
                    VALUES (?, ?, ?, ?)
                    """,
                    (seg_id, atype_id, metric_name, base_val + random.randint(-2, 5)),
                )
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path of the SQLite database to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start from scratch each time

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
        print(f"Augmented synthetic database created at: {db_path.resolve()}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
