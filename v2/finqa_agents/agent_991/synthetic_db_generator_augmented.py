import argparse
import sqlite3
import random
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* database generator purposefully creates a more elaborate
schema than the minimal version so that an LLM‐based agent must navigate a
longer reasoning chain (and resist several distractions) to arrive at the
correct cash-flow short-fall percentage for 2011.

Key modelling ideas for added complexity:
1.  Operating Cash-Flow data are stored *per business segment*; the overall
    company figure must be obtained by aggregating those rows for the given
    year.
2.  A generic `metrics` catalogue and related tables track many different
    financial KPIs (only one of which is the one we need).
3.  Additional years and metrics – completely irrelevant to the question –
    are inserted as noise.
4.  Units are stored explicitly, including a deliberate mixture of "million"
    and "billion" units to force correct unit handling by the tooling layer.

Even though the schema is larger, **all information required for the answer
is still present and internally consistent**.  The correct plan will:       
    • fetch the *target* value for metric "Operating Cash Flow" in 2011        
    • aggregate the *actual* values across the three business segments        
    • compute the difference (short-fall) and convert units where necessary   
    • express the short-fall as a percentage of the target.
"""

# ---------------------------------------------------------------------------
# Helper functions to build schema & populate synthetic data
# ---------------------------------------------------------------------------


def create_schema(con: sqlite3.Connection) -> None:
    cur = con.cursor()

    # Drop existing tables so re-running the generator always yields
    # a consistent fresh database.
    cur.executescript(
        """
        DROP TABLE IF EXISTS unit_conversions;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS performance_targets;
        DROP TABLE IF EXISTS operating_cash_flow_segment;
        DROP TABLE IF EXISTS segments;
        """
    )

    # Conversion table – lets us convert millions <-> billions easily.
    cur.execute(
        """
        CREATE TABLE unit_conversions (
            from_unit TEXT,
            to_unit   TEXT,
            factor    REAL,
            PRIMARY KEY (from_unit, to_unit)
        );
        """
    )

    # Catalogue of metrics.
    cur.execute(
        """
        CREATE TABLE metrics (
            metric_id INTEGER PRIMARY KEY,
            name       TEXT UNIQUE NOT NULL,
            preferred_unit TEXT NOT NULL
        );
        """
    )

    # Target table – stores min / target / max for each KPI & year.
    cur.execute(
        """
        CREATE TABLE performance_targets (
            year            INTEGER,
            metric_id       INTEGER,
            min_value       REAL,
            target_value    REAL,
            max_value       REAL,
            unit            TEXT NOT NULL,
            PRIMARY KEY (year, metric_id),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )

    # Business segments catalogue.
    cur.execute(
        """
        CREATE TABLE segments (
            segment_id INTEGER PRIMARY KEY,
            segment_name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Actual operating cash-flow per segment.
    cur.execute(
        """
        CREATE TABLE operating_cash_flow_segment (
            year         INTEGER,
            segment_id   INTEGER,
            cash_flow    REAL,          -- numeric value
            unit         TEXT NOT NULL, -- 'billion' or 'million'
            PRIMARY KEY (year, segment_id),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )

    con.commit()


def populate_unit_conversions(cur: sqlite3.Cursor) -> None:
    conversions = [
        ("million", "billion", 0.001),
        ("billion", "million", 1000.0),
    ]
    cur.executemany(
        "INSERT INTO unit_conversions (from_unit, to_unit, factor) VALUES (?, ?, ?);",
        conversions,
    )


def populate_catalogues(cur: sqlite3.Cursor) -> None:
    # Metrics
    metrics = [
        (1, "Operating Cash Flow", "billion"),
        (2, "Earnings Per Share", "dollar"),
        (3, "Free Cash Flow", "billion"),  # distractor
        (4, "Return on Equity", "percent"),  # distractor
    ]
    cur.executemany(
        "INSERT INTO metrics (metric_id, name, preferred_unit) VALUES (?, ?, ?);",
        metrics,
    )

    # Segments
    segments = [
        (1, "Utility"),
        (2, "Wholesale Commodities"),
        (3, "Other"),
    ]
    cur.executemany(
        "INSERT INTO segments (segment_id, segment_name) VALUES (?, ?);",
        segments,
    )


def populate_performance_targets(cur: sqlite3.Cursor) -> None:
    # We insert multiple metrics and years to add noise. Values except those
    # explicitly mentioned are randomly generated but plausible.

    years = [2010, 2011, 2012]
    for year in years:
        # Operating Cash Flow (metric_id = 1)
        if year == 2011:
            min_v, target_v, max_v = 2.97, 3.35, 3.70  # as per scenario (billions)
        else:
            # Generate plausible synthetic numbers for other years
            base = random.uniform(2.5, 3.5)
            min_v = round(base, 2)
            target_v = round(base + 0.4, 2)
            max_v = round(base + 0.8, 2)
        cur.execute(
            "INSERT INTO performance_targets (year, metric_id, min_value, target_value, max_value, unit) "
            "VALUES (?, 1, ?, ?, ?, 'billion');",
            (year, min_v, target_v, max_v),
        )

        # Add distractor targets for EPS (metric_id = 2)
        eps_min = round(random.uniform(4.0, 6.0), 2)
        eps_target = round(eps_min + 0.5, 2)
        eps_max = round(eps_target + 0.5, 2)
        cur.execute(
            "INSERT INTO performance_targets (year, metric_id, min_value, target_value, max_value, unit) "
            "VALUES (?, 2, ?, ?, ?, 'dollar');",
            (year, eps_min, eps_target, eps_max),
        )

        # Add distractor targets for Free Cash Flow (metric_id = 3)
        fcf_min = round(random.uniform(1.0, 2.0), 2)
        fcf_target = round(fcf_min + 0.3, 2)
        fcf_max = round(fcf_target + 0.4, 2)
        cur.execute(
            "INSERT INTO performance_targets (year, metric_id, min_value, target_value, max_value, unit) "
            "VALUES (?, 3, ?, ?, ?, 'billion');",
            (year, fcf_min, fcf_target, fcf_max),
        )


def populate_operating_cash_flow_segment(cur: sqlite3.Cursor) -> None:
    # Insert actual segment data for 2011 that *sums* to 3.129 (i.e. 3.35 - 0.221)
    year = 2011
    total_actual_billion = 3.129
    # We'll split across segments with arbitrary but plausible numbers that sum up correctly
    util = round(random.uniform(1.8, 2.2), 3)
    wh = round(random.uniform(0.8, 1.0), 3)
    other = round(total_actual_billion - util - wh, 3)
    segment_rows = [
        (year, 1, util, "billion"),
        (year, 2, wh, "billion"),
        (year, 3, other, "billion"),
    ]

    cur.executemany(
        "INSERT INTO operating_cash_flow_segment (year, segment_id, cash_flow, unit) VALUES (?,?,?,?);",
        segment_rows,
    )

    # Add distractor years (values totally random)
    for year in [2010, 2012]:
        for seg_id in [1, 2, 3]:
            cash = round(random.uniform(0.5, 2.5), 3)
            # Use a mixture of billion and million units to increase complexity
            if random.random() < 0.4:
                unit = "million"
                # convert value so that *numeric* is in million if unit changed
                cash_million = cash * 1000
                cash_val = cash_million
            else:
                unit = "billion"
                cash_val = cash
            cur.execute(
                "INSERT INTO operating_cash_flow_segment (year, segment_id, cash_flow, unit) VALUES (?,?,?,?);",
                (year, seg_id, cash_val, unit),
            )


def populate_data(con: sqlite3.Connection) -> None:
    cur = con.cursor()
    populate_unit_conversions(cur)
    populate_catalogues(cur)
    populate_performance_targets(cur)
    populate_operating_cash_flow_segment(cur)
    con.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure the directory exists
    Path(args.output).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    # Create / overwrite the database
    con = sqlite3.connect(args.output)
    try:
        create_schema(con)
        populate_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
