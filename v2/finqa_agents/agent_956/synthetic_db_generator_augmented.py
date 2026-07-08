import argparse
import sqlite3
import random
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the synthetic database generator introduces a
richer schema and a larger amount of distractor data, thereby forcing an
agent to perform a multi-hop reasoning chain to arrive at the correct
answer (the increase in Industrial Packaging sales from 2007 → 2008).

Schema (v2 – augmented & noisy):

    segments
        id              INTEGER PRIMARY KEY
        segment_name    TEXT UNIQUE NOT NULL

    financial_metrics
        id              INTEGER PRIMARY KEY
        metric_name     TEXT UNIQUE NOT NULL   -- e.g. "sales", "operating_profit", "assets"

    segment_financials
        segment_id      INTEGER NOT NULL       -- FK → segments(id)
        year            INTEGER NOT NULL
        metric_id       INTEGER NOT NULL       -- FK → financial_metrics(id)
        value           INTEGER NOT NULL       -- stored as integer-million USD (no $ / commas)
        PRIMARY KEY (segment_id, year, metric_id)

The *segment_financials* table now holds *all* financial facts and links to
both *segments* and *financial_metrics*.  This forces an agent to:

 1. Look-up the segment ID for "Industrial Packaging".
 2. Look-up the metric ID for "sales".
 3. Query the fact table for each year.
 4. Compute the difference.

To make the environment more challenging, we add:
  • Three extra business segments with plausible-looking numbers
  • Multiple financial metrics (sales, operating_profit, assets) for each
    segment/year pair
  • Data spanning 2005-2011 so an agent cannot rely on positional indices
    or hard-coded assumptions
"""

SEGMENTS = [
    "Industrial Packaging",        # <- *target* segment
    "Printing Papers",
    "Forest Products",
    "Consumer Packaging",
]

METRICS = [
    "sales",              # <- *target* metric
    "operating_profit",
    "assets",
]

# Canonical (ground-truth) sales for Industrial Packaging (USD millions)
IND_PACK_SALES = {
    2007: 5245,
    2008: 7690,
    2009: 8890,
}

# For years outside 2007-2009 or for non-sales metrics we will generate
# random but *plausible* integers so that an agent must filter correctly.
YEARS: List[int] = list(range(2005, 2012))  # 2005-2011 inclusive


def _random_money(low: int = 1000, high: int = 12000) -> int:
    """Generate a pseudo-random integer representing millions of dollars."""
    return random.randint(low, high)


def insert_base_tables(cur: sqlite3.Cursor) -> Tuple[dict, dict]:
    """Create *segments* and *financial_metrics* tables and insert rows.

    Returns
    -------
    (segment_id_map, metric_id_map)
        Convenience dictionaries mapping name → primary-key IDs.
    """
    cur.execute("DROP TABLE IF EXISTS segments")
    cur.execute("DROP TABLE IF EXISTS financial_metrics")

    cur.execute("""
        CREATE TABLE segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_name TEXT UNIQUE NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT UNIQUE NOT NULL
        )
    """)

    # Populate segments
    segment_id_map = {}
    for name in SEGMENTS:
        cur.execute("INSERT INTO segments (segment_name) VALUES (?)", (name,))
        segment_id_map[name] = cur.lastrowid

    # Populate metrics
    metric_id_map = {}
    for name in METRICS:
        cur.execute("INSERT INTO financial_metrics (metric_name) VALUES (?)", (name,))
        metric_id_map[name] = cur.lastrowid

    return segment_id_map, metric_id_map


def insert_financial_facts(cur: sqlite3.Cursor, seg_ids: dict, met_ids: dict) -> None:
    """Populate *segment_financials* with both ground-truth and distractor data."""

    cur.execute("DROP TABLE IF EXISTS segment_financials")
    cur.execute("""
        CREATE TABLE segment_financials (
            segment_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            metric_id   INTEGER NOT NULL,
            value       INTEGER NOT NULL,
            PRIMARY KEY (segment_id, year, metric_id),
            FOREIGN KEY (segment_id)  REFERENCES segments(id),
            FOREIGN KEY (metric_id)   REFERENCES financial_metrics(id)
        )
    """)

    # 1. Insert *true* sales figures for Industrial Packaging (2007-2009)
    ind_pack_id = seg_ids["Industrial Packaging"]
    sales_metric_id = met_ids["sales"]
    for yr, val in IND_PACK_SALES.items():
        cur.execute(
            """INSERT INTO segment_financials (segment_id, year, metric_id, value)
                   VALUES (?, ?, ?, ?)""",
            (ind_pack_id, yr, sales_metric_id, val),
        )

    # 2. Insert *other* metrics for Industrial Packaging
    for yr in YEARS:
        for metric_name in METRICS:
            if metric_name == "sales":
                # We already inserted 2007-2009 true values; need synthetic for others
                if yr in IND_PACK_SALES:
                    continue  # already done
                val = _random_money()
            else:
                val = _random_money()
            cur.execute(
                "INSERT OR IGNORE INTO segment_financials (segment_id, year, metric_id, value) VALUES (?,?,?,?)",
                (ind_pack_id, yr, met_ids[metric_name], val),
            )

    # 3. Insert data for *other* segments (all metrics, all years)
    for seg_name in SEGMENTS:
        if seg_name == "Industrial Packaging":
            continue  # already handled
        seg_id = seg_ids[seg_name]
        for yr in YEARS:
            for metric_name in METRICS:
                cur.execute(
                    "INSERT INTO segment_financials (segment_id, year, metric_id, value) VALUES (?,?,?,?)",
                    (seg_id, yr, met_ids[metric_name], _random_money()),
                )


def create_augmented_database(path: str) -> None:
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Make PRNG deterministic for reproducibility
    random.seed(42)

    seg_ids, met_ids = insert_base_tables(cur)
    insert_financial_facts(cur, seg_ids, met_ids)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI ENTRY-POINT
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate *augmented* synthetic finance database for Industrial Packaging use-case",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination SQLite file (will be overwritten if exists)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
