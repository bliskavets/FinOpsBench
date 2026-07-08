import argparse
import os
import sqlite3
from random import randint, uniform


def create_augmented_database(db_path: str):
    """Create a richer SQLite database modelling multiple business segments, many
    financial metrics and several years of data.  The schema is designed so
    that answering the original question (Theme Parks operating profit margin
    for 2014) requires several hops:

    1. Resolve the segment id by its human-readable name ("Theme Parks").
    2. Resolve the metric ids for both revenue and operating income before D&A.
    3. Retrieve the values for the given (segment, metric, year) tuples.

    Extra segments, years, and metrics are inserted as noise so that an agent
    has to reason about which pieces of data are truly relevant.
    """

    # Delete any pre-existing file to keep the generation idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema definition
    # ---------------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE segments (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financials (
            year        INTEGER NOT NULL,
            segment_id  INTEGER NOT NULL,
            metric_id   INTEGER NOT NULL,
            value       REAL    NOT NULL,
            PRIMARY KEY (year, segment_id, metric_id),
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Reference data
    # ---------------------------------------------------------------------

    segments = [
        (1, "Theme Parks"),
        (2, "Film"),
        (3, "Cable Networks"),
        (4, "Sky"),
    ]
    cur.executemany("INSERT INTO segments (id, name) VALUES (?, ?);", segments)

    metrics = [
        (1, "revenue"),
        (2, "operating_income_before_depr_amort"),
        (3, "operating_costs"),
        (4, "capital_expenditures"),
        (5, "visitors"),
        (6, "advertising_expenses"),
    ]
    cur.executemany("INSERT INTO metrics (id, name) VALUES (?, ?);", metrics)

    # Helper maps for readability when inserting
    seg_id = {name: sid for sid, name in segments}
    metric_id = {name: mid for mid, name in metrics}

    # ---------------------------------------------------------------------
    # Insert canonical data needed to answer the question
    # ---------------------------------------------------------------------

    canonical_values = [
        # (year, segment_name, metric_name, value)
        (2013, "Theme Parks", "revenue", 2235),
        (2014, "Theme Parks", "revenue", 2623),
        (2015, "Theme Parks", "revenue", 3339),
        (2013, "Theme Parks", "operating_income_before_depr_amort", 943),
        (2014, "Theme Parks", "operating_income_before_depr_amort", 1096),
        (2015, "Theme Parks", "operating_income_before_depr_amort", 1464),
    ]

    # ---------------------------------------------------------------------
    # Insert additional (distractor) data for other metrics / segments / years
    # ---------------------------------------------------------------------

    # Generate some random but plausible numbers for other segments and metrics
    extra_rows = []
    for year in (2013, 2014, 2015):
        for s_name in ("Film", "Cable Networks", "Sky"):
            # Random revenue between 1 and 6 billion
            extra_rows.append((year, s_name, "revenue", randint(1200, 6000)))
            # Random operating income
            extra_rows.append((year, s_name, "operating_income_before_depr_amort", randint(200, 2500)))
            # Other metrics
            extra_rows.append((year, s_name, "operating_costs", randint(800, 5000)))
            extra_rows.append((year, s_name, "capital_expenditures", randint(50, 400)))
            extra_rows.append((year, s_name, "advertising_expenses", randint(30, 800)))

        # For Theme Parks, add noisy metrics that are irrelevant to the answer
        extra_rows.append((year, "Theme Parks", "operating_costs", randint(800, 5000)))
        extra_rows.append((year, "Theme Parks", "capital_expenditures", randint(50, 400)))
        extra_rows.append((year, "Theme Parks", "advertising_expenses", randint(30, 800)))
        extra_rows.append((year, "Theme Parks", "visitors", randint(8000, 12000)))

    # Combine canonical and extra rows
    all_rows = canonical_values + extra_rows

    cur.executemany(
        "INSERT INTO financials (year, segment_id, metric_id, value) VALUES (?, ?, ?, ?);",
        [
            (yr, seg_id[s_name], metric_id[m_name], val)
            for yr, s_name, m_name, val in all_rows
        ],
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)