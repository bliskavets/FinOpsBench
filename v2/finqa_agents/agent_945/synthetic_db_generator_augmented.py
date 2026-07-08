import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
This *augmented* database generator enriches the simple catastrophe-loss schema
by
1.  Introducing a **summary** table that keeps the yearly total (similar to the
    previous version, but now called `catastrophe_losses_summary`).
2.  Introducing a **detail** table that stores quarterly, per-event breakout of
    the same losses.  An agent therefore has two potential paths to obtain the
    final number:   (i) read the summary directly or (ii) aggregate the detail
    rows.  The latter is a deliberately longer reasoning path.
3.  Adding **distractor** tables (market indices, weather events, reinsurance
    contracts, etc.) that are *plausible* yet irrelevant for answering the
    target question, thereby increasing the search space for the agent.

All numeric values are synthetic but crafted so that the *totals* for the years
2015-2017 match the figures mentioned in the narrative.
"""

###############################################################################
# Constants                                                                   #
###############################################################################
# Summary numbers (values in million USD)
SUMMARY_ROWS: List[Tuple[int, float]] = [
    (2013, 194.0),
    (2014, 56.3),
    (2015, 53.8),
    (2016, 301.2),
    (2017, 1472.6),
]

# Quarterly breakdowns that add up to the yearly totals above.  Each tuple is
# (year, quarter, event_type, region, loss_million)
DETAIL_ROWS: List[Tuple[int, int, str, str, float]] = []
random.seed(42)
for year, total in SUMMARY_ROWS:
    remaining = total
    for q in range(1, 4):  # generate first three quarters randomly
        # keep each quarter within a reasonable band of the yearly total
        max_q = max(1.0, remaining / (4 - q + 1))
        loss_q = round(random.uniform(0.15, 0.35) * total, 1)
        remaining -= loss_q
        DETAIL_ROWS.append((year, q, random.choice(["Hurricane", "Flood", "Wildfire"]), random.choice(["NA", "EU", "APAC"]), loss_q))
    # fourth quarter is whatever remains to make the sum exact
    DETAIL_ROWS.append((year, 4, random.choice(["Hail", "Earthquake", "Storm"]), random.choice(["NA", "EU", "APAC"]), round(remaining, 1)))

# Some irrelevant (distractor) data -----------------------------------------------------------------
MARKET_INDICES_ROWS = [
    ("2017-12-31", "S&P 500", 2673.6),
    ("2016-12-31", "S&P 500", 2238.8),
    ("2015-12-31", "S&P 500", 2043.9),
]

REINSURANCE_ROWS = [
    (2017, "Retro Cover A", "Asia Cat Layer", 250.0),
    (2016, "Retro Cover B", "US Wind", 150.0),
]

###############################################################################
# Helper functions                                                            #
###############################################################################

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Clean slate — drop if exists
    cur.executescript(
        """
        DROP TABLE IF EXISTS catastrophe_losses_summary;
        DROP TABLE IF EXISTS catastrophe_loss_details;
        DROP TABLE IF EXISTS market_indices;
        DROP TABLE IF EXISTS reinsurance_contracts;
        """
    )

    # Core tables
    cur.execute(
        """
        CREATE TABLE catastrophe_losses_summary (
            year INTEGER PRIMARY KEY,
            pre_tax_loss_million REAL NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE catastrophe_loss_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            region TEXT NOT NULL,
            loss_million REAL NOT NULL,
            FOREIGN KEY(year) REFERENCES catastrophe_losses_summary(year)
        )
        """
    )

    # Distractor tables -------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE market_indices (
            as_of DATE NOT NULL,
            index_name TEXT NOT NULL,
            level REAL NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE reinsurance_contracts (
            year INTEGER NOT NULL,
            contract_name TEXT NOT NULL,
            coverage TEXT NOT NULL,
            limit_million REAL NOT NULL
        )
        """
    )

    conn.commit()


def _populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Summary rows
    cur.executemany(
        "INSERT INTO catastrophe_losses_summary (year, pre_tax_loss_million) VALUES (?, ?)",
        SUMMARY_ROWS,
    )

    # Detail rows
    cur.executemany(
        """
        INSERT INTO catastrophe_loss_details
        (year, quarter, event_type, region, loss_million)
        VALUES (?, ?, ?, ?, ?)
        """,
        DETAIL_ROWS,
    )

    # Distractor data
    cur.executemany(
        "INSERT INTO market_indices (as_of, index_name, level) VALUES (?, ?, ?)",
        MARKET_INDICES_ROWS,
    )

    cur.executemany(
        "INSERT INTO reinsurance_contracts (year, contract_name, coverage, limit_million) VALUES (?, ?, ?, ?)",
        REINSURANCE_ROWS,
    )

    conn.commit()

###############################################################################
# Main entry-point                                                            #
###############################################################################

def create_augmented_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        _create_schema(conn)
        _populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB with richer schema."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic database created at {args.output.resolve()}")


if __name__ == "__main__":
    main()
