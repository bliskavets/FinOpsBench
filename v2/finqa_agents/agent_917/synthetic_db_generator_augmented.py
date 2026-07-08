import argparse
import os
import sqlite3
from datetime import date


# ---------------------------------------------------------------------------
# Synthetic database generator (AUGMENTED VERSION)
# ---------------------------------------------------------------------------
# Compared to the initial "flat" generator we now model a small star-schema
# warehouse with separate *dimension* tables and a central *fact* table.
# This makes querying slightly more involved (joins required) and allows us
# to populate the database with a fair amount of distracting – yet realistic –
# data that are **not** necessary to answer the benchmark question.
#
#   fiscal_year_dim  <──┐
#                       │            ┌────────── business_segment_dim
#   metric_dim       <──┴── financial_fact ────>┤  (irrelevant here)
#
# Only two rows in `financial_fact` are actually required for the correct
# answer (the 2019 & 2018 „segment income“ numbers).  Everything else is
# filler that raises the complexity of the environment.
# ---------------------------------------------------------------------------


def create_database(db_path: str):
    """(Re)create the SQLite database with an augmented schema & data."""

    # Always start with a clean slate
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign-key constraints for data integrity
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Dimension tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE metric_dim (
            metric_id   INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL,
            category    TEXT          -- e.g. profitability, revenue, etc.
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fiscal_year_dim (
            year_id     INTEGER PRIMARY KEY,
            fiscal_year INTEGER UNIQUE NOT NULL,
            start_date  DATE,
            end_date    DATE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE business_segment_dim (
            segment_id  INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL,
            region      TEXT
        );
        """
    )

    # ------------------------------------------------------------------
    # Fact table (amounts are stored *in millions*)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE financial_fact (
            fact_id     INTEGER PRIMARY KEY,
            metric_id   INTEGER NOT NULL,
            year_id     INTEGER NOT NULL,
            segment_id  INTEGER,              -- nullable; company-wide metrics keep it NULL
            amount_mil  REAL    NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES metric_dim(metric_id),
            FOREIGN KEY (year_id)   REFERENCES fiscal_year_dim(year_id),
            FOREIGN KEY (segment_id)REFERENCES business_segment_dim(segment_id),
            UNIQUE(metric_id, year_id, segment_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimensions
    # ------------------------------------------------------------------

    # metrics (some noisy extras included)
    metrics = [
        ("net sales", "revenue"),
        ("segment income", "profitability"),
        ("gross profit", "profitability"),
        ("operating income", "profitability"),
        ("adjusted ebitda", "profitability"),
    ]

    cur.executemany(
        "INSERT INTO metric_dim (name, category) VALUES (?, ?);",
        metrics,
    )

    # fiscal years (a couple of additional years to distract the agent)
    years = [2017, 2018, 2019, 2020]
    cur.executemany(
        "INSERT INTO fiscal_year_dim (fiscal_year, start_date, end_date) VALUES (?, ?, ?);",
        [
            (y, date(y - 1, 10, 1).isoformat(), date(y, 9, 30).isoformat())
            for y in years
        ],
    )

    # business segments (not used for the question but useful noise)
    segments = [
        ("corrugated packaging", "global"),
        ("consumer packaging", "global"),
        ("land and development", "us"),
    ]
    cur.executemany(
        "INSERT INTO business_segment_dim (name, region) VALUES (?, ?);",
        segments,
    )

    # ------------------------------------------------------------------
    # Populate fact table
    # ------------------------------------------------------------------
    # Helper look-ups for FK ids
    cur.execute("SELECT metric_id, name FROM metric_dim;")
    metric_map = {name: mid for mid, name in cur.fetchall()}

    cur.execute("SELECT year_id, fiscal_year FROM fiscal_year_dim;")
    year_map = {fy: yid for yid, fy in cur.fetchall()}

    cur.execute("SELECT segment_id, name FROM business_segment_dim;")
    seg_map = {name: sid for sid, name in cur.fetchall()}

    fact_rows = []

    # Core data required for the benchmark question (company-wide metrics → segment_id NULL)
    fact_rows.extend(
        [
            (metric_map["segment income"], year_map[2019], None, 1790.2),
            (metric_map["segment income"], year_map[2018], None, 1707.6),
        ]
    )

    # Some extra noisy facts (various metrics / years / segments)
    import random
    random.seed(42)

    for fy in years:
        # random filler for each metric besides the core two rows
        for metric in [m for m in metric_map if m != "segment income"]:
            val = random.uniform(1000, 20000)
            fact_rows.append((metric_map[metric], year_map[fy], None, round(val, 1)))

        # add segment-specific numbers (which are *not* needed for the answer)
        for seg in seg_map:
            val = random.uniform(50, 5000)
            fact_rows.append((metric_map["segment income"], year_map[fy], seg_map[seg], round(val, 1)))

    cur.executemany(
        "INSERT INTO financial_fact (metric_id, year_id, segment_id, amount_mil) VALUES (?, ?, ?, ?);",
        fact_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
