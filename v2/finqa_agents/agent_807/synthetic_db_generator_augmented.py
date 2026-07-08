"""synthetic_db_generator_augmented.py – *Augmented* synthetic finance DB creator

This version expands the simple repurchase-activity database into a more
realistic (and distracting) schema.  It introduces:
    • share_repurchase_quarterly  – granular, by-quarter data
    • share_repurchase_summary    – yearly roll-ups (may *not* be exact; meant
                                     to trip up naïve agents)
    • dividend_history            – totally irrelevant to the current task
    • share_issuance_events       – more irrelevant noise

Only the quarterly table is *guaranteed* to contain the authoritative data
needed to compute the 2019 average repurchase price.
"""
from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import Any, Iterable, Tuple

###############################################################################
# Raw data (hand-crafted for determinism)                                     #
###############################################################################

# Quarterly share-repurchase figures.  Units:
#     shares_thousand  – thousands of shares
#     cost_thousand    – thousands of USD
# NOTE: For the year 2019, the totals reconcile to 2.1 million shares &
#       88.6 million USD (i.e., average price 42.19 $/shr).
_QUARTERLY_DATA: list[Tuple[int, str, float, float]] = [
    # ------ 2017 -------------------------------------------------------------
    (2017, "Q1", 0.40 * 1000, 20.0 * 1000),
    (2017, "Q2", 0.45 * 1000, 22.5 * 1000),
    (2017, "Q3", 0.48 * 1000, 24.5 * 1000),
    (2017, "Q4", 0.47 * 1000, 26.0 * 1000),
    # ------ 2018 -------------------------------------------------------------
    (2018, "Q1", 0.80 * 1000, 46.0 * 1000),
    (2018, "Q2", 0.85 * 1000, 47.5 * 1000),
    (2018, "Q3", 0.88 * 1000, 49.0 * 1000),
    (2018, "Q4", 0.87 * 1000, 52.6 * 1000),
    # ------ 2019 -------------------------------------------------------------
    (2019, "Q1", 0.60 * 1000, 25.5 * 1000),
    (2019, "Q2", 0.50 * 1000, 21.0 * 1000),
    (2019, "Q3", 0.55 * 1000, 23.1 * 1000),
    (2019, "Q4", 0.45 * 1000, 19.0 * 1000),
    # ------ 2020 (decoy year) ------------------------------------------------
    (2020, "Q1", 0.10 * 1000,  5.0 * 1000),
    (2020, "Q2", 0.00 * 1000,  0.0 * 1000),
    (2020, "Q3", 0.00 * 1000,  0.0 * 1000),
    (2020, "Q4", 0.00 * 1000,  0.0 * 1000),
]

# Yearly *summary* table – contains a purposeful rounding error for 2019 to
# discourage blind use of this table.
_SUMMARY_DATA: list[Tuple[int, float, float]] = [
    (2017, 1.8,  93.0),
    (2018, 3.4, 195.1),
    (2019, 2.1,  88.7),  # 88.7 instead of 88.6 (intentional!)
]

# Dividend history & share-issuance events – purely distractors --------------
_DIVIDENDS: list[Tuple[int, str, float]] = [
    (2017, "Q2", 0.40),
    (2018, "Q2", 0.44),
    (2019, "Q2", 0.48),
    (2020, "Q2", 0.00),  # Suspended
]

_ISSUANCES: list[Tuple[str, str, float]] = [
    ("2018-05-15", "ATM Equity Program", 25.0),  # millions of shares
    ("2020-10-01", "Employee ESPP",        1.2),
]

###############################################################################
# DB-helper functions                                                         #
###############################################################################

def _exec_many(cur: sqlite3.Cursor, sql: str, rows: Iterable[Tuple[Any, ...]]) -> None:
    cur.executemany(sql, rows)


def create_augmented_db(db_path: Path) -> None:
    """Create / overwrite the augmented SQLite database."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Reset existing objects (if any)                                       
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS share_repurchase_quarterly;
        DROP TABLE IF EXISTS share_repurchase_summary;
        DROP TABLE IF EXISTS dividend_history;
        DROP TABLE IF EXISTS share_issuance_events;
        """
    )

    # ---------------------------------------------------------------------
    # Create schema                                                         
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE share_repurchase_quarterly (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year       INTEGER NOT NULL,
            fiscal_quarter    TEXT    NOT NULL,   -- e.g., 'Q1'
            shares_thousand   REAL    NOT NULL,
            cost_thousand     REAL    NOT NULL,
            notes             TEXT
        );

        CREATE TABLE share_repurchase_summary (
            fiscal_year    INTEGER PRIMARY KEY,
            shares_million REAL    NOT NULL,
            cost_million   REAL    NOT NULL,
            notes          TEXT
        );

        CREATE TABLE dividend_history (
            fiscal_year    INTEGER,
            fiscal_quarter TEXT,
            dividend_per_share REAL,
            PRIMARY KEY (fiscal_year, fiscal_quarter)
        );

        CREATE TABLE share_issuance_events (
            event_date TEXT PRIMARY KEY,
            description TEXT,
            shares_million REAL
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate tables                                                       
    # ---------------------------------------------------------------------
    _exec_many(
        cur,
        """
        INSERT INTO share_repurchase_quarterly (
            fiscal_year, fiscal_quarter, shares_thousand, cost_thousand, notes
        ) VALUES (?, ?, ?, ?, NULL);
        """,
        _QUARTERLY_DATA,
    )

    _exec_many(
        cur,
        """
        INSERT INTO share_repurchase_summary (
            fiscal_year, shares_million, cost_million, notes
        ) VALUES (?, ?, ?, 'auto-generated');
        """,
        _SUMMARY_DATA,
    )

    _exec_many(
        cur,
        """
        INSERT INTO dividend_history (
            fiscal_year, fiscal_quarter, dividend_per_share
        ) VALUES (?, ?, ?);
        """,
        _DIVIDENDS,
    )

    _exec_many(
        cur,
        """
        INSERT INTO share_issuance_events (
            event_date, description, shares_million
        ) VALUES (?, ?, ?);
        """,
        _ISSUANCES,
    )

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_augmented_db(db_path)
    print(f"Augmented synthetic database written to: {db_path}")


if __name__ == "__main__":
    main()
