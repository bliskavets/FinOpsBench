import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple


def create_connection(db_path: Path) -> sqlite3.Connection:
    """Create a connection to the SQLite database (it will be created if it does not exist)."""
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_tables(conn: sqlite3.Connection) -> None:
    """Create an augmented (richer & more granular) schema representing the operating
    income environment.  The schema purposefully stores the data in a way that
    requires aggregation across quarters to derive annual figures.
    """
    cur = conn.cursor()

    # Master list of business segments
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            segment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            region_group TEXT NOT NULL,         -- e.g. Americas, EMEA, APAC
            is_active INTEGER NOT NULL DEFAULT 1 -- boolean 0/1
        );
        """
    )

    # Quarterly operating income for each segment (values are stored in thousands)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_operating_income_q (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            operating_income_thousands REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )

    # Consolidated company-wide operating income at the same quarterly granularity
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS consolidated_operating_income_q (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            operating_income_thousands REAL NOT NULL
        );
        """
    )

    # A couple of *decoy* tables that are not necessary for answering the
    # question but increase the overall schema complexity.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_revenues_q (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            revenue_thousands REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS marketing_expenses_q (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            expense_thousands REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

SEGMENTS: List[Tuple[str, str]] = [
    ("north america", "americas"),
    ("emea", "emea"),
    ("asia-pacific", "apac"),
    ("latin america", "americas"),
    ("connected fitness", "global"),
    # Some irrelevant extra segments to distract an agent
    ("licensing", "global"),
    ("corporate", "global"),
]


# Pre-defined quarterly operating income for 2016 (in thousands).
# These numbers sum up to the figures shown in the original table.
SEGMENT_Q_DATA_2016 = {
    "north america": [90_000, 100_000, 120_000, 98_424],      # 408,424
    "emea":          [2_500, 2_700, 3_100, 3_120],           # 11,420
    "asia-pacific":  [15_000, 16_000, 18_000, 19_338],       # 68,338
    "latin america": [-8_000, -8_200, -8_400, -9_291],       # -33,891
    "connected fitness": [-9_000, -9_500, -9_800, -8_520],   # -36,820
}

# Some (irrelevant) quarterly operating income for other years – purely noise
OTHER_YEARS = [2014, 2015, 2017]


def random_quarter_values() -> List[float]:
    """Generate four random quarterly figures (in thousands) that roughly add up to
    a random value between -50k and 150k.  Used for noise rows."""
    base = random.uniform(-50_000, 150_000)
    q_values = [base * random.uniform(0.15, 0.35) for _ in range(4)]
    # Adjust last quarter so that the sum equals `base`
    diff = base - sum(q_values)
    q_values[-1] += diff
    return q_values


def populate_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Insert segments
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT OR IGNORE INTO segments (name, region_group) VALUES (?, ?);",
        SEGMENTS,
    )
    conn.commit()

    # Helper: fetch segment_id by name
    seg_id = lambda name: cur.execute(
        "SELECT segment_id FROM segments WHERE name = ?;", (name,)
    ).fetchone()[0]

    # ------------------------------------------------------------------
    # Insert 2016 *true* quarterly data (needed for the answer)
    # ------------------------------------------------------------------
    for seg_name, quarters in SEGMENT_Q_DATA_2016.items():
        for q, value in enumerate(quarters, start=1):
            cur.execute(
                """
                INSERT INTO segment_operating_income_q (segment_id, year, quarter, operating_income_thousands)
                VALUES (?, 2016, ?, ?);
                """,
                (seg_id(seg_name), q, value),
            )

    # ------------------------------------------------------------------
    # Insert *noise* data for other years and segments
    # ------------------------------------------------------------------
    for year in OTHER_YEARS:
        for seg_name, _ in SEGMENTS:
            q_values = random_quarter_values()
            for q, value in enumerate(q_values, start=1):
                cur.execute(
                    """
                    INSERT INTO segment_operating_income_q (segment_id, year, quarter, operating_income_thousands)
                    VALUES (?, ?, ?, ?);
                    """,
                    (seg_id(seg_name), year, q, value),
                )

    # ------------------------------------------------------------------
    # Insert consolidated quarterly data – 2016 truthful figures first
    # ------------------------------------------------------------------
    true_consolidated_2016 = [0.0, 0.0, 0.0, 0.0]
    for quarters in SEGMENT_Q_DATA_2016.values():
        for q, val in enumerate(quarters):
            true_consolidated_2016[q] += val

    for q, val in enumerate(true_consolidated_2016, start=1):
        cur.execute(
            """
            INSERT INTO consolidated_operating_income_q (year, quarter, operating_income_thousands)
            VALUES (2016, ?, ?);
            """,
            (q, val),
        )

    # Now insert *noise* consolidated data for other years
    for year in OTHER_YEARS:
        base_vals = random_quarter_values()
        for q, val in enumerate(base_vals, start=1):
            cur.execute(
                """
                INSERT INTO consolidated_operating_income_q (year, quarter, operating_income_thousands)
                VALUES (?, ?, ?);
                """,
                (year, q, val),
            )

    # ------------------------------------------------------------------
    # Insert irrelevant revenue & marketing data for extra distraction
    # ------------------------------------------------------------------
    for year in [2016] + OTHER_YEARS:
        for seg_name, _ in SEGMENTS:
            q_vals_rev = random_quarter_values()
            q_vals_mkt = random_quarter_values()
            for q in range(1, 5):
                cur.execute(
                    "INSERT INTO segment_revenues_q (segment_id, year, quarter, revenue_thousands) VALUES (?, ?, ?, ?);",
                    (seg_id(seg_name), year, q, q_vals_rev[q - 1]),
                )
                cur.execute(
                    "INSERT INTO marketing_expenses_q (segment_id, year, quarter, expense_thousands) VALUES (?, ?, ?, ?);",
                    (seg_id(seg_name), year, q, q_vals_mkt[q - 1]),
                )

    conn.commit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic financial SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored / overwritten.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(db_path)
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
