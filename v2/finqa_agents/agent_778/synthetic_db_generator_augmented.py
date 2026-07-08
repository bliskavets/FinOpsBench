"""synthetic_db_generator_augmented.py
------------------------------------------------
Builds a *richer* SQLite database than the minimal one created in
`synthetic_db_generator.py`.  The augmented schema intentionally splits
information over several tables and injects additional, distracting rows
so that an agent must follow a multi-step reasoning chain to obtain the
correct answer.

Schema (ER-style)
-----------------
1. guarantee_type
        id              INTEGER PRIMARY KEY
        name            TEXT UNIQUE          -- e.g., "lease_obligations"
        description     TEXT

2. guarantees
        id              INTEGER PRIMARY KEY
        year            INTEGER              -- calendar year
        guarantee_type  INTEGER NOT NULL     -- FK → guarantee_type(id)
        amount_mm       REAL                 -- amount in millions USD
        is_parent       INTEGER NOT NULL     -- 1 = guaranteed by *parent* company

3. guarantee_source   (purely distractive meta-table)
        id              INTEGER PRIMARY KEY
        guarantee_id    INTEGER              -- FK → guarantees(id)
        source_doc      TEXT                 -- pseudo-reference to filings
        note            TEXT                 -- arbitrary comments

The only records required to compute the ground-truth answer are the two
rows in `guarantees` marked `is_parent = 1` for year 2016.  All other
rows are red-herrings.
"""
from __future__ import annotations

import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

###############################################################################
# Helper data used to populate the augmented DB                               #
###############################################################################

authentic_parent_rows: List[Tuple[int, str, float]] = [
    # year, guarantee_type_name, amount_mm
    (2016, "lease_obligations", 857.3),
    (2016, "credit_facilities", 395.6),
]

# Some extra fake guarantee categories with random numbers to mislead agents.
distractor_categories = [
    "performance_bonds",
    "fx_hedges",
    "interest_rate_swaps",
    "letters_of_credit",
    "subsidiary_backstops",
]

# Random amounts generator for distractors (in millions)
random.seed(42)

def rand_amt() -> float:
    return round(random.uniform(10.0, 900.0), 1)

###############################################################################
# Core builder                                                                #
###############################################################################

def build_db(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK constraints for safety.
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS guarantee_type (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS guarantees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            guarantee_type INTEGER NOT NULL,
            amount_mm REAL NOT NULL,
            is_parent INTEGER NOT NULL CHECK(is_parent IN (0,1)),
            FOREIGN KEY (guarantee_type) REFERENCES guarantee_type(id)
        );

        CREATE TABLE IF NOT EXISTS guarantee_source (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guarantee_id INTEGER NOT NULL,
            source_doc TEXT,
            note TEXT,
            FOREIGN KEY (guarantee_id) REFERENCES guarantees(id)
        );
        """
    )

    # Wipe any previous data (idempotency)
    for tbl in ("guarantee_source", "guarantees", "guarantee_type"):
        cur.execute(f"DELETE FROM {tbl};")

    # ------------------------------------------------------------------
    # Insert guarantee types (unique list from authentic + distractors)
    # ------------------------------------------------------------------
    all_type_names = {
        *(t[1] for t in authentic_parent_rows),
        *distractor_categories,
    }
    for name in sorted(all_type_names):
        cur.execute(
            "INSERT INTO guarantee_type(name, description) VALUES (?, ?);",
            (
                name,
                f"Synthetic description for {name.replace('_', ' ')} guarantees.",
            ),
        )

    # Helper: map name → id
    cur.execute("SELECT id, name FROM guarantee_type;")
    type_id_map = {name: gid for gid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert authentic parent-level guarantee rows (they drive the answer)
    # ------------------------------------------------------------------
    for year, g_name, amount in authentic_parent_rows:
        cur.execute(
            """
            INSERT INTO guarantees(year, guarantee_type, amount_mm, is_parent)
            VALUES (?, ?, ?, 1);
            """,
            (year, type_id_map[g_name], amount),
        )

    # ------------------------------------------------------------------
    # Insert a swarm of distractor rows (subsidiary level & other years)
    # ------------------------------------------------------------------
    # Years range: 2014-2020, skipping the authentic 2016 parent rows we already added.
    for yr in range(2014, 2021):
        for g_name in distractor_categories:
            # Random chance to skip so DB isn’t perfectly rectangular.
            if random.random() < 0.3:
                continue
            cur.execute(
                "INSERT INTO guarantees(year, guarantee_type, amount_mm, is_parent) VALUES (?,?,?,0);",
                (
                    yr,
                    type_id_map[g_name],
                    rand_amt(),
                ),
            )

    # ------------------------------------------------------------------
    # guarantee_source table – purely decorative, referencing all guarantees
    # ------------------------------------------------------------------
    cur.execute("SELECT id FROM guarantees;")
    for (g_id,) in cur.fetchall():
        cur.execute(
            "INSERT INTO guarantee_source(guarantee_id, source_doc, note) VALUES (?,?,?);",
            (
                g_id,
                "10-K / Synthetic Filing",
                "Auto-generated row; irrelevant for the task at hand.",
            ),
        )

    conn.commit()
    conn.close()

###############################################################################
# CLI                                                                        #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="SQLite DB output path (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
