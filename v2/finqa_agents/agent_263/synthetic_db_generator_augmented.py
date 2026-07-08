#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py

Builds a richer, more distractor-heavy SQLite database than the minimal version
created in *synthetic_db_generator.py*.  The schema is deliberately
normalised and peppered with additional rows that are **NOT** needed to answer
our evaluation question (percentage increase in Cadence’s goodwill gross
carrying amount between the beginning of 2015 and the end of 2016).  This
makes the environment noisier and multi-hop reasoning harder.

Schema (overview)
-----------------
1. companies
   id INTEGER PK, name TEXT UNIQUE

2. goodwill_balance_snapshot
   id INTEGER PK
   company_id  → companies.id
   snapshot_date TEXT (ISO yyyy-mm-dd)
   amount_thousands INTEGER
   snapshot_type TEXT   -- e.g. 'opening', 'closing', 'quarter', etc.

3. goodwill_movement   -- granular movements that *sum* to the snapshots but
                          are **irrelevant** to the final answer.  Added only
                          as decoys so that agents that try to roll their own
                          aggregation may stumble.
   id INTEGER PK
   company_id → companies.id
   movement_date TEXT
   amount_thousands INTEGER (positive or negative)
   reason TEXT

Only the *goodwill_balance_snapshot* rows for Cadence with
snapshot_date = '2015-01-03' (opening of 2015) and
snapshot_date = '2016-12-31' (closing of 2016)
are needed to reach the answer.

The generator is deterministic so repeated executions yield an identical DB.
"""

import argparse
import random
import sqlite3
from pathlib import Path
from datetime import date, timedelta

# ---------------------------------------------------------------------------
# Constants & deterministic RNG setup
# ---------------------------------------------------------------------------

RNG = random.Random(42)

CADENCE_NAME = "Cadence Design Systems"
OTHER_COMPANIES = [
    "Rocketick Technologies",
    "Jasper Design Automation",
    "Synopsys Inc.",
    "Mentor Graphics",
    "Altera Corporation",
]

# Goodwill snapshot data for Cadence that matters for the task
CADENCE_SNAPSHOTS = [
    ("2015-01-03", 553_767, "opening"),   # beginning of 2015
    ("2015-12-31", 560_100, "closing"),   # decoy (unused)
    ("2016-03-31", 561_500, "quarter"),   # decoy
    ("2016-06-30", 565_200, "quarter"),   # decoy
    ("2016-09-30", 570_800, "quarter"),   # decoy
    ("2016-12-31", 572_764, "closing"),   # end of 2016 (needed)
]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def random_date(start: date, end: date) -> date:
    """Return a random date between *start* and *end* inclusive."""
    delta_days = (end - start).days
    return start + timedelta(days=RNG.randint(0, delta_days))


def populate_other_companies(cursor):
    """Insert other companies and fabricate random goodwill snapshots."""
    company_ids = {}

    # Insert other companies into *companies* table
    for name in OTHER_COMPANIES:
        cursor.execute("INSERT INTO companies (name) VALUES (?)", (name,))
        company_ids[name] = cursor.lastrowid

    # Random snapshots between 2014-01-01 and 2017-12-31
    for name, cid in company_ids.items():
        for _ in range(RNG.randint(3, 8)):
            snap_date = random_date(date(2014, 1, 1), date(2017, 12, 31))
            amount = RNG.randint(100_000, 900_000)
            snapshot_type = RNG.choice(["opening", "closing", "quarter"])
            cursor.execute(
                """
                INSERT INTO goodwill_balance_snapshot
                      (company_id, snapshot_date, amount_thousands, snapshot_type)
                VALUES (?, ?, ?, ?)
                """,
                (cid, snap_date.isoformat(), amount, snapshot_type),
            )

            # Also create between 1–3 detailed movements as distractors
            for _ in range(RNG.randint(1, 3)):
                mv_date = snap_date - timedelta(days=RNG.randint(1, 90))
                mv_amount = RNG.randint(-50_000, 50_000)
                reason = RNG.choice(
                    [
                        "acquisition",
                        "impairment_test",
                        "currency_translation",
                        "adjustment",
                    ]
                )
                cursor.execute(
                    """
                    INSERT INTO goodwill_movement
                          (company_id, movement_date, amount_thousands, reason)
                    VALUES (?, ?, ?, ?)
                    """,
                    (cid, mv_date.isoformat(), mv_amount, reason),
                )


# ---------------------------------------------------------------------------
# Generator logic
# ---------------------------------------------------------------------------

def create_database(path: Path):
    if path.exists():
        path.unlink()

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Schema creation
    cur.executescript(
        """
        CREATE TABLE companies (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE goodwill_balance_snapshot (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id     INTEGER NOT NULL REFERENCES companies(id),
            snapshot_date  TEXT    NOT NULL,          -- ISO format
            amount_thousands INTEGER NOT NULL,
            snapshot_type  TEXT    NOT NULL           -- 'opening', 'closing', etc.
        );

        CREATE TABLE goodwill_movement (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id       INTEGER NOT NULL REFERENCES companies(id),
            movement_date    TEXT    NOT NULL,
            amount_thousands INTEGER NOT NULL,
            reason           TEXT    NOT NULL
        );
        """
    )

    # Insert Cadence first (id guaranteed to be 1 for simplicity)
    cur.execute("INSERT INTO companies (name) VALUES (?)", (CADENCE_NAME,))
    cadence_id = cur.lastrowid

    # Insert required Cadence snapshots (and some extra decoys for 2015-12-31 etc.)
    for snap_date, amount, s_type in CADENCE_SNAPSHOTS:
        cur.execute(
            """
            INSERT INTO goodwill_balance_snapshot
                  (company_id, snapshot_date, amount_thousands, snapshot_type)
            VALUES (?, ?, ?, ?)
            """,
            (cadence_id, snap_date, amount, s_type),
        )

    # Also add some arbitrary goodwill movements for Cadence as distractors
    for _ in range(6):
        mv_date = random_date(date(2014, 1, 1), date(2017, 12, 31))
        mv_amount = RNG.randint(-30_000, 40_000)
        reason = RNG.choice([
            "acquisition",
            "impairment_test",
            "currency_translation",
            "purchase_price_allocation",
        ])
        cur.execute(
            """
            INSERT INTO goodwill_movement
                  (company_id, movement_date, amount_thousands, reason)
            VALUES (?, ?, ?, ?)
            """,
            (cadence_id, mv_date.isoformat(), mv_amount, reason),
        )

    # Populate other companies with random data
    populate_other_companies(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the generated SQLite database.",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    create_database(output_path)


if __name__ == "__main__":
    main()
