import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
This script builds an *augmented* version of the SQLite database used in the
basic environment.  The goal is to make the schema a little more realistic and
multi–table so that an agent must perform at least one join/aggregation (via
helper tools) to arrive at the needed numbers.

Schema outline (relevant tables only):

1. fiscal_years
   - year INTEGER PRIMARY KEY
   - direct_amount INTEGER  (redundant for current task but good bait)
   - net_amount    INTEGER
   - pct_assumed_to_net REAL

2. ceded_premiums
   - id INTEGER PRIMARY KEY AUTOINCREMENT
   - year INTEGER  (FK -> fiscal_years.year)
   - line_of_business TEXT  ("Property", "Casualty", etc.)
   - amount INTEGER

3. assumed_premiums (same structure as ceded_premiums)

4. noise_unrelated (irrelevant extra data – a trap for poorly–designed agents)
   - id INTEGER PRIMARY KEY
   - note TEXT

For every fiscal year we split the aggregate ceded/assumed figures that appear
in the original table into 2–4 random line-of-business slices so that a SUM()
aggregation is required to get back to the yearly total.
"""

# ---------------------------------------------
# Hard-coded base numbers taken from the scenario
# ---------------------------------------------
BASE_NUMBERS = {
    2010: {
        "direct": 15780,
        "ceded": 5792,
        "assumed": 3516,
        "net": 13504,
        "pct": 0.26,
    },
    2009: {
        "direct": 15415,
        "ceded": 5943,
        "assumed": 3768,
        "net": 13240,
        "pct": 0.28,
    },
    2008: {
        "direct": 16087,
        "ceded": 6144,
        "assumed": 3260,
        "net": 13203,
        "pct": 0.25,
    },
    # Additional years that are *not* referenced by the question – create noise
    2011: {
        "direct": 16200,
        "ceded": 6100,
        "assumed": 3900,
        "net": 14000,
        "pct": 0.28,
    },
    2007: {
        "direct": 15050,
        "ceded": 5800,
        "assumed": 3100,
        "net": 12300,
        "pct": 0.25,
    },
}

LOB_CHOICES = [
    "Property",
    "Casualty",
    "Specialty",
    "Marine",
]

# Seed RNG for reproducibility so that the split numbers remain deterministic
random.seed(42)


# ------------------------------------------------------------
# Helper utilities
# ------------------------------------------------------------

def _split_amount(total: int) -> List[int]:
    """Split *total* into 2-4 positive integers that add up to *total*."""
    k = random.randint(2, 4)
    # Generate k-1 random cut points inside (0, total)
    cuts = sorted(random.sample(range(1, total), k - 1))
    parts = [cuts[0]] + [cuts[i] - cuts[i - 1] for i in range(1, k - 1)] + [total - cuts[-1]]
    return parts


def _prepare_lob_rows(year: int, total: int, table: str) -> List[Tuple]:
    """Create rows for ceded/assumed premiums split among lines of business."""
    parts = _split_amount(total)
    rows = []
    for amt in parts:
        lob = random.choice(LOB_CHOICES)
        rows.append((year, lob, amt))
    # Rows will be inserted via executemany into <table>_premiums (schema matches)
    return rows


# ------------------------------------------------------------
# Schema definition
# ------------------------------------------------------------
SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS fiscal_years (
    year INTEGER PRIMARY KEY,
    direct_amount INTEGER NOT NULL,
    net_amount INTEGER NOT NULL,
    pct_assumed_to_net REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS ceded_premiums (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    line_of_business TEXT NOT NULL,
    amount INTEGER NOT NULL,
    FOREIGN KEY (year) REFERENCES fiscal_years(year)
);

CREATE TABLE IF NOT EXISTS assumed_premiums (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    line_of_business TEXT NOT NULL,
    amount INTEGER NOT NULL,
    FOREIGN KEY (year) REFERENCES fiscal_years(year)
);

-- Completely unrelated noise table (decoy)
CREATE TABLE IF NOT EXISTS noise_unrelated (
    id INTEGER PRIMARY KEY,
    note TEXT
);
"""


# ------------------------------------------------------------
# Database builder
# ------------------------------------------------------------

def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # ensure a clean slate so the script is idempotent

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.executescript(SCHEMA)

        # 1) Insert fiscal_years
        fiscal_rows = [
            (yr, vals["direct"], vals["net"], vals["pct"]) for yr, vals in BASE_NUMBERS.items()
        ]
        cur.executemany(
            "INSERT INTO fiscal_years (year, direct_amount, net_amount, pct_assumed_to_net) VALUES (?, ?, ?, ?)",
            fiscal_rows,
        )

        # 2) Insert ceded & assumed slices
        ceded_batch: List[Tuple] = []
        assumed_batch: List[Tuple] = []
        for year, vals in BASE_NUMBERS.items():
            ceded_batch.extend(_prepare_lob_rows(year, vals["ceded"], "ceded"))
            assumed_batch.extend(_prepare_lob_rows(year, vals["assumed"], "assumed"))

        cur.executemany(
            "INSERT INTO ceded_premiums (year, line_of_business, amount) VALUES (?, ?, ?)",
            ceded_batch,
        )
        cur.executemany(
            "INSERT INTO assumed_premiums (year, line_of_business, amount) VALUES (?, ?, ?)",
            assumed_batch,
        )

        # 3) Populate the noise table with a few dummy rows
        cur.executemany(
            "INSERT INTO noise_unrelated (id, note) VALUES (?, ?);",
            [(1, "Nothing to see here"), (2, "Pure distraction"), (3, "Irrelevant data")],
        )

        conn.commit()


# ------------------------------------------------------------
# CLI entry point
# ------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic SQLite DB for the financial scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to create.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)


if __name__ == "__main__":
    main()
