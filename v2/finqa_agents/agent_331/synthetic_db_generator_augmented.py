import argparse
import sqlite3
import os
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py  (STEP-5)
-------------------------------------------------
This *augmented* DB generator builds upon the minimal schema used in steps 2–4
and deliberately splits the data across several related tables, while adding
irrelevant noise rows and additional years to increase the reasoning depth
required of tool-using agents.

Schema overview
---------------
1. rating_buckets
       id            INTEGER  PRIMARY KEY
       name          TEXT     UNIQUE  -- e.g. "a+/a1 to a-/a3"
       broad_class   TEXT              -- e.g. "investment grade", "speculative"
       quality_rank  INTEGER           -- lower number = better quality (helps with joins)

2. calendar_years
       id   INTEGER PRIMARY KEY
       year INTEGER UNIQUE            -- e.g. 2014

3. exposures
       id               INTEGER PRIMARY KEY
       rating_bucket_id INTEGER  REFERENCES rating_buckets(id)
       calendar_year_id INTEGER  REFERENCES calendar_years(id)
       exposure_net_usd INTEGER               -- in USD millions

4. yearly_totals  (redundant but useful distraction)
       id               INTEGER PRIMARY KEY
       calendar_year_id INTEGER UNIQUE REFERENCES calendar_years(id)
       total_exposure_usd INTEGER          -- TOTAL across all buckets per year

5. commentary  (completely irrelevant to the task – extra noise)
       id   INTEGER PRIMARY KEY
       note TEXT

Why this is harder
------------------
* Relevant figures are now two joins away (rating_buckets ↔ exposures ↔ calendar_years).
* Irrelevant rows (additional rating buckets, extra years, commentary) require the
  agent to pick the correct subset of data.
* A redundant yearly_totals table *could* be used but is **not** required –
  a trap for inattentive agents.
"""

# ------------------------------------------------------------
# 2014 data required for the correct answer
# ------------------------------------------------------------
CORE_EXPOSURES_2014: Dict[str, int] = {
    "aaa/aaa to aa-/aa3": 19202,
    "a+/a1 to a-/a3": 13940,
    "bbb+/baa1 to bbb-/baa3": 19008,
    "bb+/ba1 to b-/b3": 6384,
    "ccc+/caa1 and below": 837,
    "total": 59371,
}

# ------------------------------------------------------------
# Additional noise: other years & synthetic buckets that are NOT needed
# ------------------------------------------------------------
NOISE_EXPOSURES: List[Tuple[int, str, int]] = [
    #   (year, rating_bucket_name, exposure)
    (2013, "aaa/aaa to aa-/aa3", 12953),
    (2013, "a+/a1 to a-/a3", 12930),
    (2013, "bbb+/baa1 to bbb-/baa3", 15220),
    (2013, "bb+/ba1 to b-/b3", 6806),
    (2013, "ccc+/caa1 and below", 3415),
    (2013, "total", 51324),
    # Completely unrelated speculative buckets for 2015
    (2015, "d/ddd", 500),
    (2015, "cc/cc", 750),
    (2015, "total", 1250),
]

# Broad class helper mapping (for flavour only)
BROAD_CLASS = {
    "aaa/aaa to aa-/aa3": "investment grade",
    "a+/a1 to a-/a3": "investment grade",
    "bbb+/baa1 to bbb-/baa3": "investment grade",
    "bb+/ba1 to b-/b3": "speculative",
    "ccc+/caa1 and below": "speculative",
    "total": "aggregate",
    "d/ddd": "default",
    "cc/cc": "default",
}

QUALITY_RANK = {
    "aaa/aaa to aa-/aa3": 1,
    "a+/a1 to a-/a3": 2,
    "bbb+/baa1 to bbb-/baa3": 3,
    "bb+/ba1 to b-/b3": 4,
    "ccc+/caa1 and below": 5,
    "d/ddd": 6,
    "cc/cc": 7,
    "total": 99,  # Ensure aggregate bucket sorts last
}


# ------------------------------------------------------------
# Database builder
# ------------------------------------------------------------

def build_augmented_db(db_path: str):
    # Remove existing file to start fresh (handy for repeated runs)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys (SQLite off by default) – useful for tests/debug
    cur.execute("PRAGMA foreign_keys=ON;")

    # 1. rating_buckets
    cur.execute(
        """
        CREATE TABLE rating_buckets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            broad_class TEXT NOT NULL,
            quality_rank INTEGER NOT NULL
        );
        """
    )

    # 2. calendar_years
    cur.execute(
        """
        CREATE TABLE calendar_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );
        """
    )

    # 3. exposures (core table)
    cur.execute(
        """
        CREATE TABLE exposures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rating_bucket_id INTEGER NOT NULL,
            calendar_year_id INTEGER NOT NULL,
            exposure_net_usd INTEGER NOT NULL,
            FOREIGN KEY (rating_bucket_id) REFERENCES rating_buckets(id),
            FOREIGN KEY (calendar_year_id) REFERENCES calendar_years(id)
        );
        """
    )

    # 4. yearly_totals (redundant helper table; single row per year)
    cur.execute(
        """
        CREATE TABLE yearly_totals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_year_id INTEGER UNIQUE NOT NULL,
            total_exposure_usd INTEGER NOT NULL,
            FOREIGN KEY (calendar_year_id) REFERENCES calendar_years(id)
        );
        """
    )

    # 5. commentary – pure noise
    cur.execute(
        """
        CREATE TABLE commentary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            note TEXT
        );
        """
    )

    # --------------------------------------------------
    # Populate dimension tables first (rating_buckets, calendar_years)
    # --------------------------------------------------
    all_buckets = set(list(CORE_EXPOSURES_2014.keys()) + [row[1] for row in NOISE_EXPOSURES])
    for bucket in all_buckets:
        cur.execute(
            "INSERT INTO rating_buckets (name, broad_class, quality_rank) VALUES (?, ?, ?);",
            (bucket.lower(), BROAD_CLASS.get(bucket, "other"), QUALITY_RANK.get(bucket, 20)),
        )

    all_years = set([2014] + [row[0] for row in NOISE_EXPOSURES])
    for yr in sorted(all_years):
        cur.execute("INSERT INTO calendar_years (year) VALUES (?);", (yr,))

    # Helper to fetch IDs quickly
    def get_rating_id(bucket_name: str) -> int:
        cur.execute("SELECT id FROM rating_buckets WHERE name = ?;", (bucket_name.lower(),))
        return cur.fetchone()[0]

    def get_year_id(year_int: int) -> int:
        cur.execute("SELECT id FROM calendar_years WHERE year = ?;", (year_int,))
        return cur.fetchone()[0]

    # --------------------------------------------------
    # Populate exposures (core + noise)
    # --------------------------------------------------
    def insert_exposure(year: int, bucket: str, amount: int):
        cur.execute(
            "INSERT INTO exposures (rating_bucket_id, calendar_year_id, exposure_net_usd) VALUES (?, ?, ?);",
            (get_rating_id(bucket), get_year_id(year), amount),
        )

    # Core 2014 data
    for bucket, amt in CORE_EXPOSURES_2014.items():
        insert_exposure(2014, bucket, amt)

    # Noise rows
    for year, bucket, amt in NOISE_EXPOSURES:
        insert_exposure(year, bucket, amt)

    # --------------------------------------------------
    # Populate yearly_totals (including noise years)
    # --------------------------------------------------
    for yr in all_years:
        cur.execute(
            """
            SELECT SUM(e.exposure_net_usd)
              FROM exposures e
              JOIN rating_buckets rb ON rb.id = e.rating_bucket_id
              JOIN calendar_years cy ON cy.id = e.calendar_year_id
             WHERE cy.year = ?
               AND rb.name <> 'total'  -- exclude total row, we sum the bucket values
            """,
            (yr,),
        )
        total = cur.fetchone()[0] or 0
        cur.execute(
            "INSERT INTO yearly_totals (calendar_year_id, total_exposure_usd) VALUES (?, ?);",
            (get_year_id(yr), total),
        )

    # --------------------------------------------------
    # Commentary noise
    # --------------------------------------------------
    cur.executemany(
        "INSERT INTO commentary (note) VALUES (?);",
        [
            ("Derivative exposures are subject to market volatility.",),
            ("The figures below exclude CVA hedges.",),
            ("Internal ratings are mapped to external agencies for consistency.",),
        ],
    )

    conn.commit()
    conn.close()


# ------------------------------------------------------------
# CLI Entrypoint
# ------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (step 5)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
