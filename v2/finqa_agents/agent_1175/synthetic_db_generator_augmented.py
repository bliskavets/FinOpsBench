import argparse
import sqlite3
from pathlib import Path

# ------------------------------------------------------------
# Synthetic (augmented) database generator for the finance task
# ------------------------------------------------------------
# Compared with the minimal version, this augmented generator
# adds the following complexity layers:
#   1.     A dedicated `segments` table (1 row per top-level business segment).
#   2.     A `business_units` table that decomposes a segment into several
#          subordinate units (e.g. MS2, M&FC, GT&L for Electronic Systems).
#   3.     A `financials` fact table that records *unit-level* metrics, not
#          segment-level metrics.  Consequently, any consumer that needs the
#          operating profit of a whole segment must first find all units that
#          belong to that segment and then **aggregate** the individual unit
#          numbers.  This forces an additional hop compared with the minimal
#          database.
#   4.     Distractor data: we populate multiple other segments, units and
#          metrics that are irrelevant for answering the current question but
#          can mislead a naïve policy.
#
# The target answer (average operating profit 2008-2010 for Electronic Systems)
# remains obtainable because the three unit-level operating-profit rows for
# each year still sum to the original totals (1712, 1660, 1583).
# ------------------------------------------------------------


# ------------------------- Data section ----------------------

SEGMENTS = [
    "Electronic Systems",
    "Aeronautics",
    "Space Systems",
    "Information Systems & Global Solutions",
]

# Mapping segment  ->  list of business units
UNITS_PER_SEGMENT = {
    "Electronic Systems": [
        "Mission Systems & Sensors",  # MS2
        "Missiles & Fire Control",    # M&FC
        "Global Training & Logistics",  # GT&L
    ],
    "Aeronautics": [
        "Combat Aircraft",
        "Air Mobility",
        "Other Aeronautics Programs",
    ],
    "Space Systems": [
        "Commercial Launch Services",
        "Government Satellites",
    ],
    "Information Systems & Global Solutions": [
        "Defense & Intelligence",
        "Civil",
    ],
}

# Helper to construct primary-question data for Electronic Systems so that the
# per-year *sum* equals 1712 / 1660 / 1583 respectively.
ES_UNIT_PROFITS = {
    2010: {
        "Mission Systems & Sensors": 600,
        "Missiles & Fire Control": 650,
        "Global Training & Logistics": 462,
    },
    2009: {
        "Mission Systems & Sensors": 580,
        "Missiles & Fire Control": 620,
        "Global Training & Logistics": 460,
    },
    2008: {
        "Mission Systems & Sensors": 550,
        "Missiles & Fire Control": 595,
        "Global Training & Logistics": 438,
    },
}

# Generate some distractor operating-profit numbers for the other segments
# (values chosen arbitrarily within a plausible range)
DISTRACTOR_UNIT_PROFITS = {
    2010: {
        "Combat Aircraft": 1420,
        "Air Mobility": 1120,
        "Other Aeronautics Programs": 680,
        "Commercial Launch Services": 300,
        "Government Satellites": 450,
        "Defense & Intelligence": 510,
        "Civil": 390,
    },
    2009: {
        "Combat Aircraft": 1370,
        "Air Mobility": 1050,
        "Other Aeronautics Programs": 640,
        "Commercial Launch Services": 280,
        "Government Satellites": 420,
        "Defense & Intelligence": 495,
        "Civil": 365,
    },
    2008: {
        "Combat Aircraft": 1300,
        "Air Mobility": 990,
        "Other Aeronautics Programs": 600,
        "Commercial Launch Services": 260,
        "Government Satellites": 405,
        "Defense & Intelligence": 480,
        "Civil": 350,
    },
}

# We will also store a handful of *other* metrics (net_sales, backlog) that are
# not required for the answer, to increase noise.
OTHER_METRICS = ["net_sales", "backlog", "operating_margin"]

import random
random.seed(42)

def random_val(base):
    return round(base * (0.9 + 0.2 * random.random()), 1)

# ----------------------- Generator logic ---------------------

def create_augmented_db(db_path: str):
    # Ensure parent directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    # Drop existing objects so the script is idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS financials;
        DROP TABLE IF EXISTS business_units;
        DROP TABLE IF EXISTS segments;
        """
    )

    # Create schema
    cur.execute(
        """
        CREATE TABLE segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE business_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id) ON DELETE CASCADE,
            UNIQUE(segment_id, name)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY (unit_id) REFERENCES business_units(id) ON DELETE CASCADE,
            UNIQUE(unit_id, year, metric)
        )
        """
    )

    # ----------------- Populate segments & units --------------
    segment_id_map = {}
    unit_id_map = {}

    for seg in SEGMENTS:
        cur.execute("INSERT INTO segments(name) VALUES (?)", (seg,))
        seg_id = cur.lastrowid
        segment_id_map[seg] = seg_id

        for unit in UNITS_PER_SEGMENT[seg]:
            cur.execute(
                "INSERT INTO business_units(segment_id, name) VALUES (?,?)",
                (seg_id, unit),
            )
            unit_id_map[unit] = cur.lastrowid

    # ----------------- Populate financials -------------------
    # 1) Electronic Systems – values that matter for the task
    for year, unit_vals in ES_UNIT_PROFITS.items():
        for unit, val in unit_vals.items():
            cur.execute(
                "INSERT INTO financials(unit_id, year, metric, value) VALUES (?,?,?,?)",
                (unit_id_map[unit], year, "operating_profit", val),
            )
            # also add some random other metrics for noise
            for other_m in OTHER_METRICS:
                cur.execute(
                    "INSERT INTO financials(unit_id, year, metric, value) VALUES (?,?,?,?)",
                    (
                        unit_id_map[unit],
                        year,
                        other_m,
                        random_val(val if other_m == "operating_margin" else val * 10),
                    ),
                )

    # 2) Distractor segments – arbitrary numbers
    for year, unit_vals in DISTRACTOR_UNIT_PROFITS.items():
        for unit, val in unit_vals.items():
            cur.execute(
                "INSERT INTO financials(unit_id, year, metric, value) VALUES (?,?,?,?)",
                (unit_id_map[unit], year, "operating_profit", val),
            )
            for other_m in OTHER_METRICS:
                cur.execute(
                    "INSERT INTO financials(unit_id, year, metric, value) VALUES (?,?,?,?)",
                    (
                        unit_id_map[unit],
                        year,
                        other_m,
                        random_val(val if other_m == "operating_margin" else val * 10),
                    ),
                )

    conn.commit()
    conn.close()


# --------------------------- CLI -----------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
