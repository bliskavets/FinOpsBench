"""synthetic_db_generator_augmented.py
--------------------------------------------------------------------------
Creates a *richer* SQLite database than the original basic version.  The
schema is intentionally more granular so that obtaining a single numeric
figure now requires a join or at least two separate look-ups – this will
force an agent to chain multiple tool invocations.

High-level design
=================
1.  `line_items` – dictionary of possible roll-forward line items.  The
    *code* column is what downstream tools will reference.
2.  `yearly_amounts` – holds the actual numeric figures, referencing
    `line_items.id` via foreign key.
3.  Additional noise/decoy tables (`business_segments`, `market_rates`)
    are present to enlarge the schema and increase the search space but
    are **not** required for solving the target question.

Only the *essential* data points for computing the 2013 adjusted ending
balance (RL_END and RL_RECLASS) are guaranteed to be accurate; all other
values may be fabricated.
"""

from __future__ import annotations

import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict

# ---------------------------------------------------------------------------
# Constants – core data needed for the task
# ---------------------------------------------------------------------------

ESSENTIAL_DATA = {
    # year: { line_item_code: amount_mm }
    2014: {
        "RL_BEGIN": 681,
        "NET_GAIN_LOSS": 53,
        "RL_RECLASS": 0,
        "PROVISION": -459,
        "RL_END": 275,
    },
    2013: {
        "RL_BEGIN": 2811,
        "NET_GAIN_LOSS": -1561,
        "RL_RECLASS": -179,  # <- **required for answer**
        "PROVISION": -390,
        "RL_END": 681,       # <- **required for answer**
    },
    2012: {
        "RL_BEGIN": 3557,
        "NET_GAIN_LOSS": -1158,
        "RL_RECLASS": 0,
        "PROVISION": 412,
        "RL_END": 2811,
    },
}

# Additional fictitious years / data to add clutter
DISTRACTOR_YEARS = [2011, 2015, 2016]
LINE_ITEM_CODES = [
    "RL_BEGIN",
    "NET_GAIN_LOSS",
    "RL_RECLASS",
    "PROVISION",
    "RL_END",
    "OTHER_ADJ",
]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # Drop existing to keep script idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS yearly_amounts;
        DROP TABLE IF EXISTS line_items;
        DROP TABLE IF EXISTS business_segments;
        DROP TABLE IF EXISTS market_rates;
        """
    )

    cur.executescript(
        """
        CREATE TABLE line_items (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT UNIQUE NOT NULL,   -- e.g. RL_END
            description TEXT NOT NULL
        );

        CREATE TABLE yearly_amounts (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            line_item_id    INTEGER NOT NULL,
            amount_mm       INTEGER NOT NULL,
            FOREIGN KEY(line_item_id) REFERENCES line_items(id)
        );

        -- Irrelevant tables (noise)
        CREATE TABLE business_segments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            segment     TEXT NOT NULL,
            revenue_mm  INTEGER NOT NULL,
            year        INTEGER NOT NULL
        );

        CREATE TABLE market_rates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            rate_name   TEXT NOT NULL,
            rate_value  REAL NOT NULL,
            date        TEXT NOT NULL  -- ISO date string
        );
        """
    )
    conn.commit()


def _populate_line_items(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert distinct line-item codes; return mapping code -> id."""
    descriptions = {
        "RL_BEGIN": "Repurchase liability at beginning of period",
        "NET_GAIN_LOSS": "Net realised gains/(losses)",
        "RL_RECLASS": "Reclassification to litigation reserve",
        "PROVISION": "(Benefit)/Provision for repurchase",
        "RL_END": "Repurchase liability at end of period",
        "OTHER_ADJ": "Other miscellaneous adjustment",
    }

    cur = conn.cursor()
    for code, desc in descriptions.items():
        cur.execute(
            "INSERT INTO line_items (code, description) VALUES (?, ?);",
            (code, desc),
        )

    conn.commit()

    cur.execute("SELECT code, id FROM line_items;")
    return {code: _id for code, _id in cur.fetchall()}


def _populate_yearly_amounts(conn: sqlite3.Connection, code_to_id: Dict[str, int]) -> None:
    cur = conn.cursor()

    # Insert essential data first
    for year, items in ESSENTIAL_DATA.items():
        for code, amt in items.items():
            cur.execute(
                "INSERT INTO yearly_amounts (year, line_item_id, amount_mm) VALUES (?, ?, ?);",
                (year, code_to_id[code], amt),
            )

    # Add distractor data – random numbers for additional years / line items
    for year in DISTRACTOR_YEARS:
        for code in LINE_ITEM_CODES:
            # Skip duplicates if we already populated (shouldn't for distractor years)
            value = random.randint(-2000, 4000)
            cur.execute(
                "INSERT INTO yearly_amounts (year, line_item_id, amount_mm) VALUES (?, ?, ?);",
                (year, code_to_id[code], value),
            )

    conn.commit()


def _populate_noise_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # business_segments
    segments = ["Corporate & Investment Bank", "Consumer & Community Banking", "Asset & Wealth Management"]
    for year in range(2011, 2017):
        for seg in segments:
            revenue = random.randint(5000, 25000)
            cur.execute(
                "INSERT INTO business_segments (segment, revenue_mm, year) VALUES (?, ?, ?);",
                (seg, revenue, year),
            )

    # market_rates
    for yr in range(2011, 2017):
        for m in range(1, 13):
            cur.execute(
                "INSERT INTO market_rates (rate_name, rate_value, date) VALUES (?, ?, ?);",
                ("3M LIBOR", round(random.uniform(0.1, 5.0), 3), f"{yr}-{m:02d}-01"),
            )
    conn.commit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        _create_tables(conn)
        code_to_id = _populate_line_items(conn)
        _populate_yearly_amounts(conn, code_to_id)
        _populate_noise_tables(conn)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target SQLite DB path (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    db_file = Path(args.output).expanduser().resolve()
    create_augmented_database(db_file)
    print(f"Augmented synthetic finance database created at {db_file}")


if __name__ == "__main__":
    main()
