import argparse
import os
import sqlite3
from datetime import date

"""
synthetic_db_generator_augmented.py
------------------------------------------------------------
This script builds a *richer* SQLite schema than the initial
version.  The goal is to introduce additional indirection and
potential distractors so that an LLM-based agent must reason
through multiple hops (and possibly irrelevant noise) to arrive
at the correct figures for the SpringSoft acquisition carried
out by Synopsys.

Schema overview
===============
1. acquisitions
   • id (PK)
   • acquirer
   • target_company
   • announce_date
   • close_date
   • total_purchase_consideration_thousands

2. allocation_items
   • id (PK)
   • acquisition_id  → acquisitions.id (FK)
   • line_item                       (e.g., "goodwill")
   • amount_thousands               (signed INT)

3. intangible_details   (break-down of the identifiable intangible
   assets figure; **only** used for added complexity/distraction)
   • id (PK)
   • acquisition_id  → acquisitions.id (FK)
   • intang_type      (e.g., "technology")
   • amort_years      (INTEGER)
   • amount_thousands

Two acquisitions are inserted:
   (1) Synopsys ↔ SpringSoft  (the *relevant* one)
   (2) Synopsys ↔ FakeCo      (irrelevant noise)
"""

# ---------------------------------------------------------------------------
# Data to populate the DB
# ---------------------------------------------------------------------------
SPRINGSOFT_ACQ_ID = 1
FAKECO_ACQ_ID = 2

ACQUISITIONS = [
    # id, acquirer, target_company, announce_date, close_date, total_purchase_consideration_thousands
    (SPRINGSOFT_ACQ_ID, "Synopsys", "SpringSoft", "2012-07-30", "2012-10-31", 416_956),
    (FAKECO_ACQ_ID, "Synopsys", "FakeCo", "2014-01-10", "2014-02-15", 600_000),  # decoy
]

# allocation_items for the SpringSoft deal (the numbers match the filing)
SPRINGSOFT_ITEMS = [
    (SPRINGSOFT_ACQ_ID, "cash_paid", 373_519),
    (SPRINGSOFT_ACQ_ID, "fair_value_of_shares_to_be_acquired_through_follow_on_merger", 34_054),
    (SPRINGSOFT_ACQ_ID, "fair_value_of_equity_awards_allocated_to_purchase_consideration", 9_383),
    (SPRINGSOFT_ACQ_ID, "total_purchase_consideration", 416_956),
    (SPRINGSOFT_ACQ_ID, "goodwill", 247_482),
    (SPRINGSOFT_ACQ_ID, "identifiable_intangibles_assets_acquired", 108_867),
    (SPRINGSOFT_ACQ_ID, "cash_and_other_assets_acquired", 137_222),
    (SPRINGSOFT_ACQ_ID, "liabilities_assumed", -76_615),
]

# allocation_items for the FakeCo deal (filler / noise)
FAKECO_ITEMS = [
    (FAKECO_ACQ_ID, "cash_paid", 420_000),
    (FAKECO_ACQ_ID, "goodwill", 120_000),
    (FAKECO_ACQ_ID, "identifiable_intangibles_assets_acquired", 180_000),
    (FAKECO_ACQ_ID, "total_purchase_consideration", 600_000),
]

# intangible_details for SpringSoft (granular break-down; not directly needed
# for the core answer but useful for misdirection and extra hops if an agent
# explores them):
SPRINGSOFT_INTANGIBLES = [
    (SPRINGSOFT_ACQ_ID, "technology", 5, 60_000),
    (SPRINGSOFT_ACQ_ID, "customer_relationships", 7, 30_000),
    (SPRINGSOFT_ACQ_ID, "backlog", 3, 10_000),
    (SPRINGSOFT_ACQ_ID, "trademarks", 8, 8_867),
]

# plus some irrelevant intangible rows for the FakeCo deal
FAKECO_INTANGIBLES = [
    (FAKECO_ACQ_ID, "technology", 6, 90_000),
    (FAKECO_ACQ_ID, "customer_relationships", 8, 60_000),
    (FAKECO_ACQ_ID, "other", 4, 30_000),
]


# ---------------------------------------------------------------------------
# Helper – create & populate DB
# ---------------------------------------------------------------------------

def create_db(db_path: str):
    # Ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK constraints
    cur.execute("PRAGMA foreign_keys = ON;")

    # Schema -----------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE acquisitions (
            id INTEGER PRIMARY KEY,
            acquirer TEXT NOT NULL,
            target_company TEXT NOT NULL,
            announce_date TEXT NOT NULL,  -- ISO YYYY-MM-DD
            close_date    TEXT NOT NULL,  -- ISO YYYY-MM-DD
            total_purchase_consideration_thousands INTEGER NOT NULL
        );

        CREATE TABLE allocation_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            line_item TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );

        CREATE TABLE intangible_details (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            intang_type TEXT NOT NULL,
            amort_years INTEGER NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    # Populate acquisitions ---------------------------------------------------
    cur.executemany(
        "INSERT INTO acquisitions (id, acquirer, target_company, announce_date, close_date, total_purchase_consideration_thousands)\n         VALUES (?, ?, ?, ?, ?, ?);",
        ACQUISITIONS,
    )

    # Populate allocation_items ---------------------------------------------
    cur.executemany(
        "INSERT INTO allocation_items (acquisition_id, line_item, amount_thousands) VALUES (?, ?, ?);",
        SPRINGSOFT_ITEMS + FAKECO_ITEMS,
    )

    # Populate intangible_details -------------------------------------------
    cur.executemany(
        "INSERT INTO intangible_details (acquisition_id, intang_type, amort_years, amount_thousands) VALUES (?, ?, ?, ?);",
        SPRINGSOFT_INTANGIBLES + FAKECO_INTANGIBLES,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for the QA task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Augmented synthetic DB created at {args.output}")


if __name__ == "__main__":
    main()
