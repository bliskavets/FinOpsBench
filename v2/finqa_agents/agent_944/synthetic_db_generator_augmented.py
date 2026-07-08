import argparse
import sqlite3
from typing import List, Tuple

"""
This augmented DB generator creates a richer finance-like schema that holds data for
multiple business segments, multiple metrics and multiple years.  
The correct answer to the target question (average RMS net sales 2014-2016) is still
encoded in the DB but it is now buried inside a more generic multi-table structure
alongside many distracting facts that an agent could erroneously follow.
"""

# ---------------------------------------------------------------------------
#   Synthetic data to be loaded – kept fully deterministic for reproducibility
# ---------------------------------------------------------------------------

SEGMENTS: List[Tuple[int, str]] = [
    (1, "RMS"),          # Rotary & Mission Systems  – the segment of interest
    (2, "MFC"),          # Missiles & Fire Control
    (3, "AERO"),         # Aeronautics
]

METRICS: List[Tuple[int, str]] = [
    (1, "net_sales"),
    (2, "operating_profit"),
    (3, "backlog"),
]

# Helper to build value rows
ValueRow = Tuple[int, int, int, int]  # (segment_id, metric_id, year, value_millions)

VALUES: List[ValueRow] = []

# --- RMS data --------------------------------------------------------------
# The *only* rows ultimately useful for the task are the three below, but we
# surround them with noise (other years, other metrics, other segments).
RMS_NET_SALES = {
    2012: 8001,
    2013: 8110,
    2014: 8732,   # <- needed
    2015: 9091,   # <- needed
    2016: 13462,  # <- needed
    2017: 14105,
}

for year, val in RMS_NET_SALES.items():
    VALUES.append((1, 1, year, val))  # segment 1 = RMS, metric 1 = net_sales

# Add some other RMS metrics that are irrelevant to the question
RMS_OTHER_METRICS = {
    2: {2014: 936, 2015: 844, 2016: 906},      # operating_profit
    3: {2014: 13300, 2015: 30100, 2016: 28400} # backlog
}
for metric_id, yearly_map in RMS_OTHER_METRICS.items():
    for y, v in yearly_map.items():
        VALUES.append((1, metric_id, y, v))

# --- MFC data --------------------------------------------------------------
MFC_NET_SALES = {2014: 6050, 2015: 5740, 2016: 5420, 2017: 5600}
for y, v in MFC_NET_SALES.items():
    VALUES.append((2, 1, y, v))  # segment 2, metric net_sales

# add dummy operating profit
for y, ns in MFC_NET_SALES.items():
    VALUES.append((2, 2, y, int(ns * 0.1)))

# --- Aeronautics data ------------------------------------------------------
AERO_NET_SALES = {2013: 14700, 2014: 15020, 2015: 15310, 2016: 15825}
for y, v in AERO_NET_SALES.items():
    VALUES.append((3, 1, y, v))

# ---------------------------------------------------------------------------
#                              DB CREATION
# ---------------------------------------------------------------------------

def create_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop old objects to keep the generator idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS segment_financial_values;
        DROP TABLE IF EXISTS financial_metrics;
        DROP TABLE IF EXISTS segments;
        """
    )

    # Lookup tables
    cur.execute(
        """
        CREATE TABLE segments(
            id INTEGER PRIMARY KEY,
            code TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_metrics(
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Main fact table (wide schema would work but narrow one adds extra hops)
    cur.execute(
        """
        CREATE TABLE segment_financial_values(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            value_millions INTEGER NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(id),
            FOREIGN KEY(metric_id)  REFERENCES financial_metrics(id)
        );
        """
    )

    # Populate lookup tables
    cur.executemany("INSERT INTO segments(id, code) VALUES (?, ?);", SEGMENTS)
    cur.executemany("INSERT INTO financial_metrics(id, name) VALUES (?, ?);", METRICS)

    # Populate fact table
    cur.executemany(
        """
        INSERT INTO segment_financial_values (segment_id, metric_id, year, value_millions)
        VALUES (?, ?, ?, ?)
        """,
        [(seg, met, yr, val) for seg, met, yr, val in VALUES],
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
#                               CLI ENTRYPOINT
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite DB that will be (re)created.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
