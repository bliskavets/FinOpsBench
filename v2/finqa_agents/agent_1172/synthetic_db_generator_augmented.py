#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py
-----------------------------------
This is the *augmented* version of the database builder.  We purposefully add
richer structure and distracting data so that solving the target question is
still possible – but no longer trivial – and requires multiple reasoning hops.

Schema (single table for simplicity, multiple logical categories)
----------------------------------------------------------------
financial_items(
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    fiscal_year INTEGER NOT NULL,
    item_type   TEXT    NOT NULL,   -- e.g. "debt", "capital", "liquidity"
    item_name   TEXT    NOT NULL,   -- e.g. "notes_payable"
    amount_mn   REAL    NOT NULL    -- value expressed in millions
);

Populated data (excerpt)
-----------------------
• FY-2006  – debt items:  notes_payable, current_portion_long_term_debt,
                         long_term_debt
             capital items: total_debt, stockholders_equity,
                            minority_interests, total_capital
             liquidity items (decoys): cash_and_equivalents, short_term_investments

• FY-2005  – same layout, but with the 2005 numbers from the narrative (not
             strictly needed for the answer, yet useful to enlarge the search
             space and generate potential traps).

The important property is that *total_debt* is stored as a **capital** item –
there is *no* dedicated tool that returns it directly.  An agent must either:
  a) build the figure from the granular debt components, **or**
  b) realise that the capital table happens to contain it.

Our reference plan (see `correct_plan_augmented.py`) follows path (a):
fetch each granular debt component, sum them, then compute the required
percentage.
"""

import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Hard-coded numbers extracted from the scenario / table
# ---------------------------------------------------------------------------
FY2006_ROWS = [
    #  fiscal_year, item_type, item_name,                         amount_mn
    (2006, "debt",     "notes_payable",                         1503),
    (2006, "debt",     "current_portion_long_term_debt",       2131),
    (2006, "debt",     "long_term_debt",                       2415),

    # Capital structure (provides distracting shortcuts)
    (2006, "capital",  "total_debt",                            6049),
    (2006, "capital",  "stockholders_equity",                  5772),
    (2006, "capital",  "minority_interests",                   1136),
    (2006, "capital",  "total_capital",                        12957),

    # Liquidity (pure decoys)
    (2006, "liquidity", "cash_and_equivalents",                  250),
    (2006, "liquidity", "short_term_investments",                800),
]

FY2005_ROWS = [
    (2005, "debt",     "notes_payable",                         299),
    (2005, "debt",     "current_portion_long_term_debt",       1638),
    (2005, "debt",     "long_term_debt",                       4255),
    (2005, "capital",  "total_debt",                            6192),
    (2005, "capital",  "stockholders_equity",                  5676),
    (2005, "capital",  "minority_interests",                   1133),
    (2005, "capital",  "total_capital",                        13001),
    (2005, "liquidity", "cash_and_equivalents",                  310),
    (2005, "liquidity", "short_term_investments",                720),
]

ALL_ROWS = FY2006_ROWS + FY2005_ROWS


# ---------------------------------------------------------------------------
# DB creation logic
# ---------------------------------------------------------------------------

def create_db(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS financial_items")
    cur.execute(
        """
        CREATE TABLE financial_items (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            item_type   TEXT    NOT NULL,
            item_name   TEXT    NOT NULL,
            amount_mn   REAL    NOT NULL,
            UNIQUE(fiscal_year, item_name)
        )
        """
    )

    cur.executemany(
        "INSERT INTO financial_items (fiscal_year, item_type, item_name, amount_mn) VALUES (?,?,?,?)",
        ALL_ROWS,
    )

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
        help="Destination path of the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_db(db_path)
    print(f"[synthetic_db_generator_augmented] Database created at {db_path}")


if __name__ == "__main__":
    main()