#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py

This augmented version of the database generator creates a *richer* schema with
multiple related tables and assorted distractor records.  The design forces an
agent to perform at least two joins (or, when using the provided tools, to make
multiple tool calls) in order to obtain the two critical data points necessary
for the task:
    1. Number of non-vested share awards (in thousands) as of 2009-05-31.
    2. Weighted-average grant-date fair value (USD) for the same batch.

Schema (ER-style overview)
==========================
award_types (id PK, label) ──┐
                            │          ┌────────────────────────┐
award_dates (id PK, iso_date)┤◄─────── stock_award_batches ─────┤ (id PK,
                            │          │  batch_code UNIQUE     │
                            └──────────┤  award_type_id  FK ▶ award_types.id
                                        │  date_id       FK ▶ award_dates.id
                                        │  share_awards_thousands INTEGER
                                        └────────────────────────┘

fair_value_history (id PK,
                   batch_code FK ▶ stock_award_batches.batch_code,
                   fair_value REAL,
                   as_of TEXT)  ← allows multiple historical prices / distractors

Additional distraction is provided via extra rows for other award types and
other dates.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import Sequence, Tuple

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Canonical (truth-bearing) constants
# ---------------------------------------------------------------------------
TARGET_BATCH_CODE = "NV_20090531"  # Non-Vested, as of 2009-05-31

# ---------------------------------------------------------------------------
# Data to insert
# ---------------------------------------------------------------------------

award_type_rows: Sequence[Tuple[int, str]] = [
    (1, "non-vested"),
    (2, "vested"),
    (3, "granted"),
    (4, "forfeited"),  # distractor types
]

award_date_rows: Sequence[Tuple[int, str]] = [
    (1, "2009-05-31"),
    (2, "2008-05-31"),
    (3, "2007-05-31"),
    (4, "2010-05-31"),  # future date distractor
]

stock_award_batch_rows: Sequence[Tuple[int, str, int, int, int]] = [
    # id, batch_code, award_type_id, date_id, share_awards_thousands
    (100, TARGET_BATCH_CODE, 1, 1, 762),  # ← correct row
    # --- Distractors -----------------------------------------------------
    (101, "NV_20080531", 1, 2, 518),
    (102, "NV_20070531", 1, 3, 278),
    (103, "GR_20090531", 3, 1, 430),
    (104, "VT_20090531", 2, 1, -159),
]

# multiple historical fair values per batch   (id, batch_code, fair_value, as_of)
fair_value_history_rows: Sequence[Tuple[int, str, float, str]] = [
    (1, TARGET_BATCH_CODE, 42.0, "2009-05-31"),  # true value
    # Historical changes / distractors
    (2, TARGET_BATCH_CODE, 39.5, "2010-05-31"),  # later re-estimation
    (3, "NV_20080531", 39.0, "2008-05-31"),
    (4, "NV_20070531", 37.0, "2007-05-31"),
    (5, "GR_20090531", 43.0, "2009-05-31"),
]

# ---------------------------------------------------------------------------
# Builder helpers
# ---------------------------------------------------------------------------

def build_database(db_path: Path) -> None:
    """Create (or overwrite) the SQLite DB with the augmented schema/data."""

    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign-key enforcement
    cur.execute("PRAGMA foreign_keys = ON;")

    # ────────────────────────── Create tables ────────────────────────────
    cur.executescript(
        """
        CREATE TABLE award_types (
            id      INTEGER PRIMARY KEY,
            label   TEXT UNIQUE NOT NULL
        );

        CREATE TABLE award_dates (
            id       INTEGER PRIMARY KEY,
            iso_date TEXT UNIQUE NOT NULL  -- stored in ISO-8601 (YYYY-MM-DD)
        );

        CREATE TABLE stock_award_batches (
            id                       INTEGER PRIMARY KEY,
            batch_code               TEXT UNIQUE NOT NULL,
            award_type_id            INTEGER NOT NULL,
            date_id                  INTEGER NOT NULL,
            share_awards_thousands   INTEGER NOT NULL,
            FOREIGN KEY (award_type_id) REFERENCES award_types(id),
            FOREIGN KEY (date_id)     REFERENCES award_dates(id)
        );

        CREATE TABLE fair_value_history (
            id          INTEGER PRIMARY KEY,
            batch_code  TEXT NOT NULL,
            fair_value  REAL NOT NULL,
            as_of       TEXT NOT NULL,
            FOREIGN KEY (batch_code) REFERENCES stock_award_batches(batch_code)
        );
        """
    )

    # ───────────────────────── Insert data ───────────────────────────────
    cur.executemany(
        "INSERT INTO award_types (id, label) VALUES (?, ?);",
        award_type_rows,
    )
    cur.executemany(
        "INSERT INTO award_dates (id, iso_date) VALUES (?, ?);",
        award_date_rows,
    )
    cur.executemany(
        """
        INSERT INTO stock_award_batches
            (id, batch_code, award_type_id, date_id, share_awards_thousands)
        VALUES (?, ?, ?, ?, ?);
        """,
        stock_award_batch_rows,
    )
    cur.executemany(
        """
        INSERT INTO fair_value_history
            (id, batch_code, fair_value, as_of)
        VALUES (?, ?, ?, ?);
        """,
        fair_value_history_rows,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> None:  # pragma: no cover
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with multiple tables and distractor data.",
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args(argv)

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
