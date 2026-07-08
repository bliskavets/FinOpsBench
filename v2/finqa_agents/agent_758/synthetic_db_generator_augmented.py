"""synthetic_db_generator_augmented.py

Augmented synthetic‐finance database generator
==============================================
This script produces a **richer, more granular** SQLite database than the one
created in step-2.  It deliberately decomposes the information needed to answer
our question so that an agent must:
    • join across tables (years  ➜  sponsorship_commitments)
    • aggregate rows (sum of all *minimum* commitments)
    • ignore distracting, irrelevant data (other commitment types / tables)

Schema (high-level)
-------------------
1. years
   ├─ year_id INTEGER  PK
   └─ descriptor TEXT  (e.g. "2012", "2017 and thereafter")

2. sponsorship_commitments
   ├─ commitment_id INTEGER PK
   ├─ year_id       INTEGER  FK → years(year_id)
   ├─ commitment_type TEXT   ("minimum", "incentive", "product")
   └─ amount_usd_thousands INTEGER
      • Stored in *thousands* of USD exactly as in the scenario.

3. marketing_channels (irrelevant noise to mislead naïve agents)
   Simple lookup table with fabricated spend data.

The correct path to the answer still exists but now requires two hops and a
filter/aggregation step.
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from random import randint, seed

# ---------------------------------------------------------------------------
# Constants – the real figures required to solve the task (in thousands USD)
# ---------------------------------------------------------------------------
MINIMUM_COMMITMENTS = {
    "2012": 52855,
    "2013": 46910,
    "2014": 42514,
    "2015": 22689,
    "2016": 3580,
    "2017 and thereafter": 966,
}

# We will fabricate some additional descriptors and commitment types to add
# noise – they **do not** affect the correct answer when the filter
# `commitment_type = 'minimum'` is applied.
EXTRA_DESCRIPTORS = ["2018", "2019", "2020"]
COMMITMENT_TYPES = ["minimum", "incentive", "product"]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables for the augmented schema."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS marketing_channels;
        DROP TABLE IF EXISTS sponsorship_commitments;
        DROP TABLE IF EXISTS years;

        CREATE TABLE years (
            year_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            descriptor  TEXT    UNIQUE NOT NULL
        );

        CREATE TABLE sponsorship_commitments (
            commitment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id       INTEGER NOT NULL,
            commitment_type TEXT NOT NULL,
            amount_usd_thousands INTEGER NOT NULL,
            FOREIGN KEY (year_id) REFERENCES years(year_id)
        );

        -- Completely irrelevant to the task but useful as distractors.
        CREATE TABLE marketing_channels (
            channel_id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel_name TEXT UNIQUE,
            annual_spend_thousands INTEGER
        );
        """
    )


def _populate_years(cur: sqlite3.Cursor) -> None:
    """Insert year descriptors into `years` and return mapping descriptor→id."""
    descriptors = list(MINIMUM_COMMITMENTS.keys()) + EXTRA_DESCRIPTORS
    for desc in descriptors:
        cur.execute("INSERT OR IGNORE INTO years (descriptor) VALUES (?);", (desc,))

    # Fetch mapping
    cur.execute("SELECT year_id, descriptor FROM years;")
    return {desc: yr_id for yr_id, desc in cur.fetchall()}


def _populate_commitments(cur: sqlite3.Cursor, year_map: dict[str, int]) -> None:
    """Insert rows into `sponsorship_commitments`.

    We insert:
        • The true *minimum* commitments for each relevant year.
        • Random *incentive* and *product* rows for every descriptor (noise).
    """
    # Insert the true minimum rows
    for desc, amount in MINIMUM_COMMITMENTS.items():
        cur.execute(
            """
            INSERT INTO sponsorship_commitments
                (year_id, commitment_type, amount_usd_thousands)
            VALUES (?, 'minimum', ?);
            """,
            (year_map[desc], amount),
        )

    # Add random noise rows for every descriptor and type != 'minimum'
    seed(42)  # deterministic randomness
    for desc in year_map.keys():
        for ctype in (t for t in COMMITMENT_TYPES if t != "minimum"):
            # fabricate an amount between 1k and 25k (thousands USD)
            amount = randint(1000, 25000)
            cur.execute(
                """
                INSERT INTO sponsorship_commitments
                    (year_id, commitment_type, amount_usd_thousands)
                VALUES (?, ?, ?);
                """,
                (year_map[desc], ctype, amount),
            )


def _populate_marketing_channels(cur: sqlite3.Cursor) -> None:
    """Insert irrelevant marketing channel spend data (pure distractor)."""
    channels = [
        ("Social Media", 18500),
        ("TV", 22200),
        ("Print", 7300),
        ("Outdoor", 5400),
        ("Influencer", 16750),
    ]
    cur.executemany(
        "INSERT INTO marketing_channels (channel_name, annual_spend_thousands) VALUES (?, ?);",
        channels,
    )


def build_database(db_path: Path) -> None:
    """Create the augmented SQLite database at *db_path*."""
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    year_map = _populate_years(cur)
    _populate_commitments(cur, year_map)
    _populate_marketing_channels(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance DB for the sponsorship commitments task.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
