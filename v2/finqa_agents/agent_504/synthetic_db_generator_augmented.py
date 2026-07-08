import argparse
import os
import sqlite3
from typing import List, Tuple


###############################################################################
# Helper routines for populating the database with richer, more distracting
# synthetic data while still preserving the key figures required to answer the
# question.  The goal is to force an agent to reason through joins and to pick
# the correct acquisition subset rather than simply pulling a global metric.
###############################################################################

KEY_ACQUISITION_ID = 1  # Mark-Winkler portfolio that contains the numbers we need


def _create_schema(conn: sqlite3.Connection) -> None:
    """Create a multi-table schema with referential integrity."""
    cur = conn.cursor()

    # Master table describing each acquisition (only a handful are needed here)
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id              INTEGER PRIMARY KEY,
            name            TEXT NOT NULL,
            description     TEXT,
            acquisition_date TEXT
        );
        """
    )

    # Each metric is stored *per acquisition*; an agent therefore has to know
    # which acquisition to query or otherwise navigate the data.
    cur.execute(
        """
        CREATE TABLE acquisition_metrics (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            metric_name    TEXT NOT NULL,
            metric_value   REAL NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    # A completely unrelated table that could mislead an agent if it tries to
    # indiscriminately search for similar column names.
    cur.execute(
        """
        CREATE TABLE market_indicators (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            indicator TEXT,
            year      INTEGER,
            value     REAL
        );
        """
    )

    conn.commit()


def _seed_acquisitions(cur: sqlite3.Cursor) -> None:
    """Insert four acquisitions.  Only the first one holds the critical answer."""
    acquisitions: List[Tuple[int, str, str, str]] = [
        (
            KEY_ACQUISITION_ID,
            "Mark Winkler Portfolio",
            "D.C. metro area suburban office & light industrial properties",
            "2006-02-15",
        ),
        (
            2,
            "Bremner Healthcare Real Estate",
            "National healthcare development & management firm",
            "2007-02-10",
        ),
        (
            3,
            "Houston Land & Storage Facility",
            "161 acres land plus 12-acre container storage facility",
            "2007-09-30",
        ),
        (
            4,
            "Savannah Industrial Portfolio",
            "Industrial real-estate properties in Savannah, GA",
            "2006-09-15",
        ),
    ]
    cur.executemany(
        "INSERT INTO acquisitions (id, name, description, acquisition_date) VALUES (?,?,?,?);",
        acquisitions,
    )


def _seed_acquisition_metrics(cur: sqlite3.Cursor) -> None:
    """Populate per-acquisition metrics; include several distractors."""

    # fmt: off
    metrics: List[Tuple[int, str, float]] = [
        # --- Mark-Winkler (critical) ---
        (KEY_ACQUISITION_ID, "operating rental properties",     602_011),
        (KEY_ACQUISITION_ID, "undeveloped land",                154_300),
        (KEY_ACQUISITION_ID, "total real estate investments",   756_311),  # numerator
        (KEY_ACQUISITION_ID, "other assets",                     10_478),
        (KEY_ACQUISITION_ID, "lease related intangible assets",  86_047),
        (KEY_ACQUISITION_ID, "goodwill",                         14_722),
        (KEY_ACQUISITION_ID, "total assets acquired",           867_558),  # denominator
        (KEY_ACQUISITION_ID, "debt assumed",                   -148_527),
        (KEY_ACQUISITION_ID, "other liabilities assumed",        -5_829),

        # --- Bremner (noise) ---
        (2, "total real estate investments", 31_000),
        (2, "total assets acquired",        47_100),

        # --- Houston Land (noise) ---
        (3, "total real estate investments", 64_100),
        (3, "total assets acquired",        89_700),

        # --- Savannah (noise) ---
        (4, "total real estate investments", 150_000),
        (4, "total assets acquired",        196_200),
    ]
    # fmt: on

    cur.executemany(
        "INSERT INTO acquisition_metrics (acquisition_id, metric_name, metric_value) VALUES (?,?,?);",
        metrics,
    )


def _seed_market_indicators(cur: sqlite3.Cursor) -> None:
    """Insert random macro-economic indicators to add further distraction."""
    dummy = [
        ("10-Year Treasury Yield", 2006, 4.8),
        ("10-Year Treasury Yield", 2007, 4.6),
        ("Fed Funds Rate", 2006, 5.25),
        ("Fed Funds Rate", 2007, 4.25),
        ("CPI Inflation", 2006, 3.2),
        ("CPI Inflation", 2007, 2.8),
    ]
    cur.executemany(
        "INSERT INTO market_indicators (indicator, year, value) VALUES (?,?,?);",
        dummy,
    )


###############################################################################
# Public entry-point used by the evaluation harness
###############################################################################

def generate_db(db_path: str) -> None:
    """Create (or replace) the SQLite database at the specified path."""
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)

    _create_schema(conn)

    cur = conn.cursor()
    _seed_acquisitions(cur)
    _seed_acquisition_metrics(cur)
    _seed_market_indicators(cur)

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create (defaults to synthetic_finance.db).",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
