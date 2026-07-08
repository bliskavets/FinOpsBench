import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
===================================
Creates a richer SQLite database that models Snap-on's equity-based award
information across multiple dimensions (year, award type, balance timing).
The schema is deliberately more elaborate than what is strictly necessary so
that an agent has to traverse several tables – and therefore several tool
calls – to arrive at the numbers that matter for the final calculation.

Fixes vs. previous buggy version
--------------------------------
The prior iteration attempted to use the assignment expression (:=) directly
in a for-loop header (`for yr in years := [...]`), which is illegal Python
syntax.  The walrus operator can only appear in expressions, not in the `in`
clause of a `for` statement.  The corrected version assigns the list to a
variable on its own line and then iterates over it.

Schema
------
1. fiscal_year
      id   INTEGER PRIMARY KEY AUTOINCREMENT
      year INTEGER UNIQUE               -- e.g. 2013

2. award_type
      id   INTEGER PRIMARY KEY AUTOINCREMENT
      name TEXT UNIQUE                  -- e.g. "non-vested performance awards"

3. award_balance
      id              INTEGER PRIMARY KEY AUTOINCREMENT
      fiscal_year_id  INTEGER NOT NULL  -- FK → fiscal_year(id)
      award_type_id   INTEGER NOT NULL  -- FK → award_type(id)
      timing          TEXT NOT NULL     -- "beginning" | "end"
      balance_thousand INTEGER NOT NULL -- balance expressed in thousands of shares

Foreign-key constraints are enabled so that inappropriate inserts will fail
while generating the DB.
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def _create_tables(cur: sqlite3.Cursor) -> None:  # noqa: ANN001
    """Create the three core tables with foreign-key constraints enabled."""
    cur.execute("PRAGMA foreign_keys = ON")

    cur.execute("DROP TABLE IF EXISTS award_balance")
    cur.execute("DROP TABLE IF EXISTS award_type")
    cur.execute("DROP TABLE IF EXISTS fiscal_year")

    cur.execute(
        """
        CREATE TABLE fiscal_year (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE award_type (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE award_balance (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id   INTEGER NOT NULL,
            award_type_id    INTEGER NOT NULL,
            timing           TEXT    NOT NULL,
            balance_thousand INTEGER NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(id),
            FOREIGN KEY (award_type_id)  REFERENCES award_type(id)
        )
        """
    )


def _insert_dimension_data(cur: sqlite3.Cursor) -> Tuple[dict, dict]:  # noqa: ANN001
    """Populate fiscal_year and award_type tables.  Returns two mapping dicts."""
    # Years we want in the DB (a bit wider than necessary to add noise)
    years: List[int] = [2010, 2011, 2012, 2013, 2014]
    cur.executemany("INSERT INTO fiscal_year (year) VALUES (?)", [(y,) for y in years])

    # Award types – only one is needed, the rest are distractors
    award_types = [
        "non-vested performance awards",  # the one that matters
        "vested awards",
        "stock-settled SARS",
        "cash-settled SARS",
    ]
    cur.executemany("INSERT INTO award_type (name) VALUES (?)", [(name,) for name in award_types])

    # Build mapping dictionaries for convenience
    cur.execute("SELECT id, year FROM fiscal_year")
    fy_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, name FROM award_type")
    at_map = {row[1]: row[0] for row in cur.fetchall()}

    return fy_map, at_map


def _insert_balances(cur: sqlite3.Cursor, fy_map: dict, at_map: dict) -> None:  # noqa: ANN001
    """Insert synthetic balances including distractors."""
    rows: List[Tuple[int, int, str, int]] = []

    # Key numbers for the required calculation (END-of-year balances)
    rows.extend(
        [
            (fy_map[2012], at_map["non-vested performance awards"], "end", 509),
            (fy_map[2013], at_map["non-vested performance awards"], "end", 381),
        ]
    )

    # Additional timing values to make the table noisy
    rows.extend(
        [
            (fy_map[2012], at_map["non-vested performance awards"], "beginning", 460),
            (fy_map[2013], at_map["non-vested performance awards"], "beginning", 509),
        ]
    )

    # Distractor award types with plausible numbers
    for yr in [2012, 2013]:
        for timing, val in [("beginning", 900 + yr % 100), ("end", 950 + yr % 100)]:
            rows.append((fy_map[yr], at_map["vested awards"], timing, val))

    # Another set of distractors: stock-settled SARS across multiple years
    all_years: List[int] = [2010, 2011, 2012, 2013, 2014]
    for yr in all_years:
        rows.append((fy_map[yr], at_map["stock-settled SARS"], "end", 50 + yr % 7))

    # Bulk insert
    cur.executemany(
        """
        INSERT INTO award_balance (fiscal_year_id, award_type_id, timing, balance_thousand)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )


def create_db(path: Path) -> None:
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    _create_tables(cur)
    fy_map, at_map = _insert_dimension_data(cur)
    _insert_balances(cur, fy_map, at_map)

    conn.commit()
    conn.close()


###############################################################################
# Script entry point                                                          #
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to SQLite DB file to create (will be overwritten if exists).",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent:
        db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)


if __name__ == "__main__":
    main()
