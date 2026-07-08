import argparse
import sqlite3
import random
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This augmented generator creates a richer schema than the minimal one so that the
agent needs to pick the *right* path through extra (potentially distracting)
information.

Schema:
1. segments               – master table of every operating segment the firm reports.
2. yearly_financials      – yearly figures (these are the numbers that matter for
                             answering the question).
3. quarterly_financials   – purely distractors; each record contains the amount of
                             a quarter (Q1-Q4).  The yearly value does *not* equal
                             the sum of the four quarterly values to avoid an easy
                             cross-check.

Only the yearly_financials for the two target segments (large & secondary market
same-store) contain the *precise* values from the disclosure so that the correct
answer is still reachable.  Everything else is synthetic noise.
"""

TARGET_SEGMENTS: List[Tuple[str, str]] = [
    ("large market same store", "large"),
    ("secondary market same store", "secondary"),
]

# Some additional segments that are irrelevant for the final answer but add clutter
NOISE_SEGMENTS: List[Tuple[str, str]] = [
    ("emerging market same store", "emerging"),
    ("international joint venture", "international"),
    ("non-same store and other", "other"),
    ("development pipeline", "development"),
]

# Hard-coded yearly amounts (in thousands USD) for the *important* segments
YEARLY_VALUES = {
    ("large market same store", 2014): 174_957,
    ("large market same store", 2015): 168_872,
    ("secondary market same store", 2014): 86_058,
    ("secondary market same store", 2015): 85_008,
}


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            segment_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL,
            market_type  TEXT,
            is_active    INTEGER DEFAULT 1
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_financials (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            amount      REAL NOT NULL,
            measure     TEXT DEFAULT 'expense',
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarterly_financials (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            quarter     INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            amount      REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )
    conn.commit()


def insert_segments(conn: sqlite3.Connection):
    cur = conn.cursor()
    for name, mkt in TARGET_SEGMENTS + NOISE_SEGMENTS:
        cur.execute(
            "INSERT OR IGNORE INTO segments (name, market_type) VALUES (?, ?);",
            (name, mkt),
        )
    conn.commit()


def insert_yearly_financials(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Important rows – exact values
    for (segment, yr), amt in YEARLY_VALUES.items():
        cur.execute(
            """
            INSERT INTO yearly_financials (segment_id, year, amount)
            SELECT segment_id, ?, ?
            FROM segments WHERE name = ?;
            """,
            (yr, amt, segment),
        )

    # Synthetic noise – random yearly numbers for the other segments / years
    rng = random.Random(42)
    for name, _ in NOISE_SEGMENTS:
        for yr in (2013, 2014, 2015, 2016):
            amount = rng.randint(50_000, 200_000)
            cur.execute(
                """
                INSERT INTO yearly_financials (segment_id, year, amount)
                SELECT segment_id, ?, ? FROM segments WHERE name = ?
                ON CONFLICT DO NOTHING;
                """,
                (yr, amount, name),
            )
    conn.commit()


def insert_quarterly_financials(conn: sqlite3.Connection):
    cur = conn.cursor()
    rng = random.Random(99)
    for row in cur.execute("SELECT segment_id, name FROM segments"):
        sid, _ = row
        for yr in (2014, 2015):
            for q in range(1, 5):
                # Totally synthetic, does *not* add up to yearly amount intentionally
                amount = rng.randint(10_000, 60_000)
                cur.execute(
                    "INSERT INTO quarterly_financials (segment_id, year, quarter, amount) VALUES (?, ?, ?, ?);",
                    (sid, yr, q, amount),
                )
    conn.commit()


def main(output_path: str):
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        insert_segments(conn)
        insert_yearly_financials(conn)
        insert_quarterly_financials(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Where to write the SQLite database")
    args = parser.parse_args()
    main(args.output)