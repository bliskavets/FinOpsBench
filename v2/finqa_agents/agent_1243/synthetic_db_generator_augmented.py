import argparse
import sqlite3
from random import randint

"""
-------------------------------------------------------------------------------
synthetic_db_generator_augmented.py
-------------------------------------------------------------------------------
This *augmented* database is intentionally more elaborate than the minimal
version so that agents must perform several hops (and face a few distractors)
to obtain the numbers required to answer the question:

    "What is the percentage of fully-insured memberships among the total
     commercial medical membership (for the latest reported year)?"

Schema
------
1. membership_type
       id   INTEGER PRIMARY KEY
       name TEXT UNIQUE                    -- e.g. "fully_insured", "aso", ...

2. product_segment
       id   INTEGER PRIMARY KEY
       name TEXT UNIQUE                    -- e.g. "commercial_medical", ...

3. membership_counts
       membership_type_id INTEGER          -- FK → membership_type(id)
       segment_id         INTEGER          -- FK → product_segment(id)
       year               INTEGER          -- reporting year (2006-2009 here)
       member_count       INTEGER          -- actual number of members
       PRIMARY KEY (membership_type_id, segment_id, year)

Only a subset of rows are *actually* needed to answer the question (the
2008 counts for the commercial_medical segment), but many additional /
irrelevant rows are inserted to make the environment noisier.
-------------------------------------------------------------------------------
"""

def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Drop existing tables for idempotency
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS membership_counts;
        DROP TABLE IF EXISTS membership_type;
        DROP TABLE IF EXISTS product_segment;
        """
    )

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE membership_type (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE product_segment (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE membership_counts (
            membership_type_id INTEGER NOT NULL,
            segment_id         INTEGER NOT NULL,
            year               INTEGER NOT NULL,
            member_count       INTEGER NOT NULL,
            PRIMARY KEY (membership_type_id, segment_id, year),
            FOREIGN KEY (membership_type_id) REFERENCES membership_type(id),
            FOREIGN KEY (segment_id)         REFERENCES product_segment(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate lookup tables
    # ------------------------------------------------------------------
    membership_types = [
        (1, "fully_insured"),
        (2, "aso"),
        (3, "total"),
        (4, "partial"),        # noise
        (5, "supplemental"),   # noise
    ]
    cur.executemany("INSERT INTO membership_type VALUES (?,?);", membership_types)

    segments = [
        (1, "smart_plans_consumer"),
        (2, "other_commercial"),
        (3, "commercial_medical"),
        (4, "dental"),               # noise
        (5, "vision"),               # noise
    ]
    cur.executemany("INSERT INTO product_segment VALUES (?,?);", segments)

    # Helper dicts for FK resolution below
    type_id = {name: tid for tid, name in membership_types}
    seg_id  = {name: sid for sid, name in segments}

    # ------------------------------------------------------------------
    # INSERT **True** data for 2008 (needed for the task)
    # ------------------------------------------------------------------
    true_rows_2008 = [
        # membership_type, segment, year, member_count
        ("fully_insured", "commercial_medical", 2008, 1_978_800),
        ("aso",           "commercial_medical", 2008, 1_642_000),
        ("total",         "commercial_medical", 2008, 3_620_800),

        ("fully_insured", "smart_plans_consumer", 2008, 392_500),
        ("aso",           "smart_plans_consumer", 2008, 277_500),
        ("total",         "smart_plans_consumer", 2008, 670_000),

        ("fully_insured", "other_commercial", 2008, 1_586_300),
        ("aso",           "other_commercial", 2008, 1_364_500),
        ("total",         "other_commercial", 2008, 2_950_800),
    ]

    prepared_rows = [
        (type_id[mt], seg_id[seg], yr, cnt)
        for mt, seg, yr, cnt in true_rows_2008
    ]

    cur.executemany(
        "INSERT INTO membership_counts VALUES (?,?,?,?);",
        prepared_rows,
    )

    # ------------------------------------------------------------------
    # Add distracting historical and future data (2006-2009) for ALL
    # membership types & segments with pseudo-random numbers so that an
    # agent must select the correct year/segment.
    # ------------------------------------------------------------------
    years_of_noise = [2006, 2007, 2009]
    for yr in years_of_noise:
        for mt in ["fully_insured", "aso", "total", "partial", "supplemental"]:
            for seg in ["smart_plans_consumer", "other_commercial", "commercial_medical", "dental", "vision"]:
                # Skip if the row already exists (true 2008 data inserted above)
                if yr == 2008 and mt in {"fully_insured", "aso", "total"} and seg in {
                    "smart_plans_consumer", "other_commercial", "commercial_medical"
                }:
                    continue
                # Generate a random but plausible membership count
                base = randint(50_000, 2_000_000)
                cur.execute(
                    "INSERT OR IGNORE INTO membership_counts VALUES (?,?,?,?);",
                    (type_id[mt], seg_id[seg], yr, base),
                )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB should be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
