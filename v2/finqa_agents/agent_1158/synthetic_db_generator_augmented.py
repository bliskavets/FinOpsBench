import argparse
import random
import sqlite3
from pathlib import Path

"""Synthetic DB generator (augmented version)
------------------------------------------------
The augmented schema models **multiple corporate acquisitions** so that the
information relevant to the AES → DPL transaction is hidden among unrelated
records.  An agent has to

1. Identify the correct acquisition (based on the acquirer name mentioned in
   the scenario – “AES”).
2. Look-up the individual line-items of the purchase-price allocation that are
   needed for the computation (goodwill & net assets acquired).
3. Perform the percentage calculation outside the database layer.

Schema (SQLite)
===============
acquisitions
    id                INTEGER PRIMARY KEY AUTOINCREMENT
    acquirer          TEXT            -- name of the acquiring company
    target            TEXT            -- name of the target company
    announcement_year INTEGER         -- year when the deal was announced
    total_price       REAL            -- headline purchase consideration (M$)

purchase_price_allocations
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    acquisition_id  INTEGER NOT NULL  -- FK → acquisitions.id
    item            TEXT              -- e.g. "goodwill"
    amount          REAL              -- value in millions (negative == liability)

The generator creates **three** acquisitions:
  1. The real one we care about (AES acquires DPL Inc.)
  2. Two noisy distractors with randomised numbers so that naïve agents may
     pick up the wrong deal.
"""

# ---------------------------------------------------------------------------
# Hard-coded ground-truth numbers for the AES ↔ DPL transaction
# ---------------------------------------------------------------------------
AES_DPL_LINE_ITEMS = {
    "cash": 116,
    "accounts_receivable": 278,
    "inventory": 124,
    "other_current_assets": 41,
    "property_plant_and_equipment": 2549,
    "intangible_assets_subject_to_amortization": 166,
    "intangible_assets_indefinite_lived": 5,
    "regulatory_assets": 201,
    "other_noncurrent_assets": 58,
    "current_liabilities": -401,
    "non_recourse_debt": -1255,
    "deferred_taxes": -558,
    "regulatory_liabilities": -117,
    "other_noncurrent_liabilities": -195,
    "redeemable_preferred_stock": -18,
    "net_identifiable_assets_acquired": 994,
    "goodwill": 2489,
    "net_assets_acquired": 3483,
}

# Percentage check (debug only – not stored in DB)
assert round((AES_DPL_LINE_ITEMS["goodwill"] / AES_DPL_LINE_ITEMS["net_assets_acquired"]) * 100) == 71

# ---------------------------------------------------------------------------
# Random helpers to fabricate noisy acquisitions
# ---------------------------------------------------------------------------
NOISY_ACQUIRERS = [
    ("XYZ Energy", "SolarNova Corp."),
    ("Northern Utilities", "MidWest Power"),
]

ITEM_NAMES_OF_INTEREST = ["goodwill", "net_assets_acquired"]


def _random_line_items() -> dict[str, float]:
    """Create a randomised set of line-items for a distractor acquisition."""
    # Focus on the two important lines plus some filler noise.
    goodwill = random.uniform(100, 1000)
    net_assets = goodwill / random.uniform(0.1, 0.9)  # ensure non-trivial ratio

    items = {
        "goodwill": round(goodwill, 2),
        "net_assets_acquired": round(net_assets, 2),
    }

    # Add 5 random filler rows (names & numbers don’t matter for the task).
    filler_names = [f"filler_item_{i}" for i in range(5)]
    for name in filler_names:
        items[name] = round(random.uniform(-500, 1500), 2)
    return items


# ---------------------------------------------------------------------------
# DB creation routine
# ---------------------------------------------------------------------------

def create_augmented_db(path: str):
    db_file = Path(path)
    if db_file.exists():
        db_file.unlink()  # fresh build every time for reproducibility

    conn = sqlite3.connect(db_file.as_posix())
    cur = conn.cursor()

    # Enable FK constraints explicitly (required in SQLite)
    cur.execute("PRAGMA foreign_keys = ON;")

    # Create tables
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquirer TEXT,
            target TEXT,
            announcement_year INTEGER,
            total_price REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE purchase_price_allocations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            item TEXT NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    # -------------------------------------------------------------------
    # Insert the AES → DPL ground-truth acquisition
    # -------------------------------------------------------------------
    cur.execute(
        "INSERT INTO acquisitions (acquirer, target, announcement_year, total_price) VALUES (?, ?, ?, ?)",
        ("AES", "DPL Inc.", 2011, 3483),
    )
    aes_acq_id = cur.lastrowid

    cur.executemany(
        "INSERT INTO purchase_price_allocations (acquisition_id, item, amount) VALUES (?, ?, ?)",
        [(aes_acq_id, name, amount) for name, amount in AES_DPL_LINE_ITEMS.items()],
    )

    # -------------------------------------------------------------------
    # Insert noisy distractor acquisitions
    # -------------------------------------------------------------------
    for acquirer, target in NOISY_ACQUIRERS:
        total_price = random.uniform(500, 6000)
        year = random.choice(range(2008, 2015))
        cur.execute(
            "INSERT INTO acquisitions (acquirer, target, announcement_year, total_price) VALUES (?, ?, ?, ?)",
            (acquirer, target, year, total_price),
        )
        acq_id = cur.lastrowid
        items = _random_line_items()
        cur.executemany(
            "INSERT INTO purchase_price_allocations (acquisition_id, item, amount) VALUES (?, ?, ?)",
            [(acq_id, name, amount) for name, amount in items.items()],
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point so that the script can be called as a standalone executable
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
