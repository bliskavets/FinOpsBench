import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

###############################################################################
#  Synthetic database (augmented version)                                      #
###############################################################################
# In the original, a single table with three rows was enough.  Here we turn   #
# the data into a small dimensional-model style warehouse with multiple       #
# business segments, fiscal years, and a larger date window.  Irrelevant      #
# rows/noise are inserted to increase search space for agents.                #
###############################################################################

SEGMENTS: List[Tuple[int, str]] = [
    (1, "Missiles and Fire Control"),          #  <- the segment relevant to the Q
    (2, "Aeronautics"),
    (3, "Space"),
    (4, "Rotary and Mission Systems"),
]

# Fiscal years we populate – we purposely go wider than we need
YEARS: List[int] = list(range(2009, 2016))

# Baseline synthetic figures for NON-MFC segments (pure noise).  We do not    #
# care about realism here; we only want them to look plausible and be         #
# distractors.  Numbers are in **millions** except margin which is percent.   #
RANDOM_NON_MFC_RANGES: Dict[str, Tuple[float, float]] = {
    "net_sales": (6_000, 17_000),
    "operating_profit": (300, 2_000),
    "operating_margin": (5.0, 20.0),
    "backlog_year_end": (8_000, 24_000),
}

# Ground-truth rows for MFC that matter for the task (2011-2013)
MFC_KEY_YEARS: Dict[int, Tuple[float, float, float, float]] = {
    # year: (net_sales, operating_profit, operating_margin_pct, backlog)
    2011: (7_463, 1_069, 14.3, 14_400),
    2012: (7_457, 1_256, 16.8, 14_700),
    2013: (7_757, 1_431, 18.4, 15_000),
}

# For years outside 2011-2013 we still add MFC rows but with different values
EXTRA_MFC_YEARS_RANGES = RANDOM_NON_MFC_RANGES  # re-use ranges to fabricate data

###############################################################################
# Helper functions                                                            #
###############################################################################

def _random_in_range(low: float, high: float) -> float:
    """Return a random float within the inclusive range [low, high)."""
    return round(random.uniform(low, high), 1)


def base_dir(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    return path

###############################################################################
# Database generation                                                         #
###############################################################################

def create_schema(cursor: sqlite3.Cursor):
    """Create tables representing a star-schema style finance data mart."""
    # Core dimension tables
    cursor.execute("DROP TABLE IF EXISTS segments")
    cursor.execute(
        """
        CREATE TABLE segments (
            segment_id   INTEGER PRIMARY KEY,
            segment_name TEXT NOT NULL UNIQUE
        )
        """
    )

    cursor.execute("DROP TABLE IF EXISTS fiscal_years")
    cursor.execute(
        """
        CREATE TABLE fiscal_years (
            fiscal_year INTEGER PRIMARY KEY CHECK (fiscal_year >= 1900)
        )
        """
    )

    # Fact table – one row per segment per fiscal year
    cursor.execute("DROP TABLE IF EXISTS segment_financials")
    cursor.execute(
        """
        CREATE TABLE segment_financials (
            segment_id         INTEGER,
            fiscal_year        INTEGER,
            net_sales          REAL,  -- millions USD
            operating_profit   REAL,  -- millions USD
            operating_margin   REAL,  -- percent
            backlog_year_end   REAL,  -- millions USD
            PRIMARY KEY (segment_id, fiscal_year),
            FOREIGN KEY (segment_id)  REFERENCES segments(segment_id),
            FOREIGN KEY (fiscal_year) REFERENCES fiscal_years(fiscal_year)
        )
        """
    )

    # A second fact table unrelated to the task (pure decoy)
    cursor.execute("DROP TABLE IF EXISTS headcount_snapshot")
    cursor.execute(
        """
        CREATE TABLE headcount_snapshot (
            segment_id   INTEGER,
            fiscal_year  INTEGER,
            total_heads  INTEGER,
            PRIMARY KEY (segment_id, fiscal_year)
        )
        """
    )


def populate_dimension_tables(cursor: sqlite3.Cursor):
    cursor.executemany("INSERT INTO segments VALUES (?, ?)", SEGMENTS)
    cursor.executemany("INSERT INTO fiscal_years VALUES (?)", [(y,) for y in YEARS])


def populate_fact_tables(cursor: sqlite3.Cursor):
    # Insert financial rows for each segment/year
    for seg_id, _ in SEGMENTS:
        if seg_id == 1:  # MFC
            for yr in YEARS:
                if yr in MFC_KEY_YEARS:
                    row = (seg_id, yr) + MFC_KEY_YEARS[yr]
                else:
                    # Fabricate extra MFC data for other years
                    row = (
                        seg_id,
                        yr,
                        _random_in_range(*EXTRA_MFC_YEARS_RANGES["net_sales"]),
                        _random_in_range(*EXTRA_MFC_YEARS_RANGES["operating_profit"]),
                        _random_in_range(*EXTRA_MFC_YEARS_RANGES["operating_margin"]),
                        _random_in_range(*EXTRA_MFC_YEARS_RANGES["backlog_year_end"]),
                    )
                cursor.execute(
                    "INSERT INTO segment_financials VALUES (?, ?, ?, ?, ?, ?)",
                    row,
                )
        else:
            # Completely random rows for distracting segments
            for yr in YEARS:
                cursor.execute(
                    "INSERT INTO segment_financials VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        seg_id,
                        yr,
                        _random_in_range(*RANDOM_NON_MFC_RANGES["net_sales"]),
                        _random_in_range(*RANDOM_NON_MFC_RANGES["operating_profit"]),
                        _random_in_range(*RANDOM_NON_MFC_RANGES["operating_margin"]),
                        _random_in_range(*RANDOM_NON_MFC_RANGES["backlog_year_end"]),
                    ),
                )

    # Populate decoy headcount table (not used for the correct answer)
    for seg_id, _ in SEGMENTS:
        for yr in YEARS:
            heads = random.randint(500, 10_000)
            cursor.execute(
                "INSERT INTO headcount_snapshot VALUES (?, ?, ?)",
                (seg_id, yr, heads),
            )


def create_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_dimension_tables(cur)
    populate_fact_tables(cur)

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite file path")
    args = parser.parse_args()

    db_path = base_dir(Path(args.output))
    create_database(db_path)
    print(f"Augmented synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
