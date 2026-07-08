import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator – Augmented Version
================================================
This script creates a *richer* SQLite database than the minimal variant.  
The goal is to make the retrieval path for the Receivables figures longer
(and thus more challenging for an agent) while still keeping the ground‐truth
answer consistent with the original scenario.

Schema (v2 – augmented):
---------------------------------
1. line_item_reference
      id      INTEGER  PRIMARY KEY
      name    TEXT     UNIQUE NOT NULL         -- e.g. "Receivables"

2. yearly_balance_sheet
      id            INTEGER  PRIMARY KEY
      line_item_id  INTEGER  REFERENCES line_item_reference(id)
      year          INTEGER  NOT NULL          -- e.g. 2014, 2015
      amount_mn     INTEGER  NOT NULL          -- amount in millions USD

3. business_segment
      id      INTEGER  PRIMARY KEY
      name    TEXT     UNIQUE NOT NULL         -- e.g. "Americas", "EMEA", "Asia"

4. segment_allocation
      id            INTEGER  PRIMARY KEY
      segment_id    INTEGER  REFERENCES business_segment(id)
      line_item_id  INTEGER  REFERENCES line_item_reference(id)
      year          INTEGER  NOT NULL
      amount_mn     INTEGER  NOT NULL          -- portion of the line item attributable to the segment

Relationships / Data‐Flow the agent *could* follow
--------------------------------------------------
(line_item_name) → line_item_reference.id  
→ (year, line_item_id) in yearly_balance_sheet  
→ optionally decompose into segment_allocation rows and re‐aggregate.

Only by *summing* the per‐segment allocations will the agent arrive at the
canonical Receivables balance for a given year.

Noise / Distractors
-------------------
• Multiple extra line items (Inventory, Cash, Debt) are inserted.  
• Additional years (2012, 2013, 2016) are inserted.  
• Segment allocations for non‐receivable line items are populated as well.

Yet, the correct totals for Receivables in 2014 and 2015 still reconcile to
47,317 **and** 39,976 respectively, preserving the original CFO impact of +7,341.
"""

# -----------------------------------------------------------------------------
# Constants – easy to tweak / extend
# -----------------------------------------------------------------------------
LINE_ITEMS = [
    "Receivables",
    "Inventory",
    "Cash & Cash Equivalents",
    "Debt",
]

BUSINESS_SEGMENTS = [
    "Americas",
    "EMEA",
    "Asia",
]

# Receivables totals that must match the scenario
RECEIVABLES_TOTALS = {
    2014: 47317,
    2015: 39976,
}

# Years for which we will create distractor data as well
EXTRA_YEARS = [2012, 2013, 2016]

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def chunk_amounts(total: int, parts: int):
    """Deterministically split `total` into `parts` pseudo-random chunks that sum back."""
    # Simple deterministic split: proportionally 40 % / 35 % / 25 %
    shares = [0.40, 0.35, 0.25]
    chunks = [int(total * s) for s in shares]
    # Due to integer rounding, adjust the last chunk so that sum == total
    diff = total - sum(chunks)
    chunks[-1] += diff
    assert sum(chunks) == total
    return chunks

# -----------------------------------------------------------------------------
# Main builder
# -----------------------------------------------------------------------------

def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # Start fresh each time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------- create schema -------------------
    cur.executescript(
        """
        CREATE TABLE line_item_reference (
            id     INTEGER PRIMARY KEY,
            name   TEXT UNIQUE NOT NULL
        );

        CREATE TABLE yearly_balance_sheet (
            id           INTEGER PRIMARY KEY,
            line_item_id INTEGER REFERENCES line_item_reference(id),
            year         INTEGER NOT NULL,
            amount_mn    INTEGER NOT NULL
        );

        CREATE TABLE business_segment (
            id    INTEGER PRIMARY KEY,
            name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE segment_allocation (
            id           INTEGER PRIMARY KEY,
            segment_id   INTEGER REFERENCES business_segment(id),
            line_item_id INTEGER REFERENCES line_item_reference(id),
            year         INTEGER NOT NULL,
            amount_mn    INTEGER NOT NULL
        );
        """
    )

    # ------------------- populate lookup tables -------------------
    cur.executemany("INSERT INTO line_item_reference(name) VALUES (?);", [(n,) for n in LINE_ITEMS])
    cur.executemany("INSERT INTO business_segment(name) VALUES (?);", [(s,) for s in BUSINESS_SEGMENTS])

    # Cache ids
    cur.execute("SELECT id, name FROM line_item_reference")
    li_id = {name: _id for _id, name in cur.fetchall()}
    cur.execute("SELECT id, name FROM business_segment")
    seg_id = {name: _id for _id, name in cur.fetchall()}

    # ------------------- populate core data -------------------
    # 1. Receivables for 2014 & 2015 – both summary and per segment
    for yr, total in RECEIVABLES_TOTALS.items():
        cur.execute(
            "INSERT INTO yearly_balance_sheet(line_item_id, year, amount_mn) VALUES (?,?,?);",
            (li_id["Receivables"], yr, total),
        )
        # split across segments
        for seg, chunk in zip(BUSINESS_SEGMENTS, chunk_amounts(total, len(BUSINESS_SEGMENTS))):
            cur.execute(
                "INSERT INTO segment_allocation(segment_id, line_item_id, year, amount_mn) VALUES (?,?,?,?);",
                (seg_id[seg], li_id["Receivables"], yr, chunk),
            )

    # 2. Distractor data – other line items and extra years
    import random

    rng = random.Random(42)  # deterministic

    for item in LINE_ITEMS:
        for yr in EXTRA_YEARS:
            # fabricate a pseudo random amount between 20k and 300k (except receivables, which would confuse)
            amount = rng.randint(20000, 300000)
            cur.execute(
                "INSERT INTO yearly_balance_sheet(line_item_id, year, amount_mn) VALUES (?,?,?);",
                (li_id[item], yr, amount),
            )
            # split into segments as well
            for seg, chunk in zip(BUSINESS_SEGMENTS, chunk_amounts(amount, len(BUSINESS_SEGMENTS))):
                cur.execute(
                    "INSERT INTO segment_allocation(segment_id, line_item_id, year, amount_mn) VALUES (?,?,?,?);",
                    (seg_id[seg], li_id[item], yr, chunk),
                )

    # Additional distractor data for Inventory / Cash / Debt in 2014–2015
    for item in ("Inventory", "Cash & Cash Equivalents", "Debt"):
        for yr in (2014, 2015):
            amount = rng.randint(50000, 250000)
            cur.execute(
                "INSERT OR IGNORE INTO yearly_balance_sheet(line_item_id, year, amount_mn) VALUES (?,?,?);",
                (li_id[item], yr, amount),
            )
            for seg, chunk in zip(BUSINESS_SEGMENTS, chunk_amounts(amount, len(BUSINESS_SEGMENTS))):
                cur.execute(
                    "INSERT INTO segment_allocation(segment_id, line_item_id, year, amount_mn) VALUES (?,?,?,?);",
                    (seg_id[seg], li_id[item], yr, chunk),
                )

    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# Entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
