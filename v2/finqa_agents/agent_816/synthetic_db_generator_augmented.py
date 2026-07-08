import argparse
import random
import sqlite3
from pathlib import Path

""" 
Augmented Synthetic Database Generator
--------------------------------------
Creates a substantially more complex SQLite database than the baseline
version while still preserving the essential information required to
answer the question:

    "By how much did the company's valuation allowance change from 2012 to 2013?"

Key design goals for the augmented DB:
1.  The answer remains recoverable (via the consolidated segment’s
    year-end balances for 2012 and 2013).
2.  Additional tables, segments and movements are introduced to increase
    the search space and to provide potential distraction.
3.  Schema is split so that the year-end balances are no longer the only
    place where the figures appear; instead, they can be re-derived from
    detailed movements.  (Future tools may choose either route.)
"""

# ------------------------------------------------------------
# Utility functions
# ------------------------------------------------------------

def random_money(min_val: int = 10000, max_val: int = 50000) -> int:
    """Return a random integer representing a money amount."""
    return random.randint(min_val, max_val)


# ------------------------------------------------------------
# Database builder
# ------------------------------------------------------------

def build_database(db_path: str):
    # Ensure parent directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop pre-existing tables to allow re-runs
    for tbl in [
        "notes",
        "allowance_movements",
        "valuation_allowance_balance",
    ]:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")

    # 1. Master table with year-end balances per business segment
    cur.execute(
        """
        CREATE TABLE valuation_allowance_balance (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            segment  TEXT NOT NULL,       -- e.g. 'consolidated', 'intl', 'legacy'
            year     INTEGER NOT NULL,
            balance  INTEGER NOT NULL     -- stored in whole USD (no commas / $)
        );
        """
    )

    # 2. Movement table (increases / decreases) feeding into balances
    cur.execute(
        """
        CREATE TABLE allowance_movements (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            segment    TEXT NOT NULL,
            year       INTEGER NOT NULL,
            movement_type TEXT CHECK(movement_type IN ('increase','decrease')),
            amount     INTEGER NOT NULL     -- positive number, sign comes from type
        );
        """
    )

    # 3. Unrelated notes table (adds noise)
    cur.execute(
        """
        CREATE TABLE notes (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            year     INTEGER,
            note     TEXT
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate tables
    # ------------------------------------------------------------------

    # Essential consolidated segment figures (taken from scenario)
    consolidated_rows = [
        ("consolidated", 2011, 21579),
        ("consolidated", 2012, 19520),
        ("consolidated", 2013, 13555),
    ]
    cur.executemany(
        "INSERT INTO valuation_allowance_balance (segment, year, balance) VALUES (?,?,?);",
        consolidated_rows,
    )

    # Add a few irrelevant segments with random data for 2011-2014
    segments_irrelevant = ["intl", "legacy", "emerging"]
    years = [2011, 2012, 2013, 2014]
    for seg in segments_irrelevant:
        for yr in years:
            cur.execute(
                "INSERT INTO valuation_allowance_balance (segment, year, balance) VALUES (?,?,?);",
                (seg, yr, random_money()),
            )

    # Populate allowance_movements so that they reconcile to year-end balances
    # For consolidated segment we use actual scenario numbers; for others we
    # fabricate.
    movement_data = []
    # Consolidated — derive movements from scenario: 2012 had no increases and
    # a 2,059 decrease; 2013 had no increases and a 5,965 decrease.
    movement_data.extend(
        [
            ("consolidated", 2012, "decrease", 2059),
            ("consolidated", 2013, "decrease", 5965),
        ]
    )
    # Random movements for other segments
    for seg in segments_irrelevant:
        for yr in years:
            mv_type = random.choice(["increase", "decrease"])
            amount = random_money(1000, 10000)
            movement_data.append((seg, yr, mv_type, amount))

    cur.executemany(
        "INSERT INTO allowance_movements (segment, year, movement_type, amount) VALUES (?,?,?,?);",
        movement_data,
    )

    # Populate notes table with noise (including the discrete tax benefit note)
    discrete_note = (
        "included in 2013 is a discrete tax benefit totaling $ 2979 associated "
        "with an entity re-organization within the company's market-based segment."
    )
    cur.execute("INSERT INTO notes (year, note) VALUES (?,?);", (2013, discrete_note))
    # Additional irrelevant notes
    for yr in years:
        cur.execute(
            "INSERT INTO notes (year, note) VALUES (?,?);",
            (yr, f"Generic explanatory note for year {yr} – value {random_money(500, 5000)}."),
        )

    conn.commit()
    conn.close()


# ------------------------------------------------------------
# Entry-point
# ------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to SQLite DB file to create"
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
