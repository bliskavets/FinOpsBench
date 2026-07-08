import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script builds a **richer** SQLite database that models several corporate
acquisitions and their detailed purchase-price allocations.  Only one of those
acquisitions (AEG by Hologic on 2006-05-02) is actually relevant to the target
question, but additional, realistic-looking noise is injected to increase the
reasoning depth required from an agent.

Schema (simplified)
===================
1. acquisitions
   id INTEGER  PK
   target_company TEXT
   acquirer TEXT
   acquisition_date TEXT  (ISO-8601)
   currency TEXT          (ISO-4217)
   total_estimated_purchase_price REAL   -- in *thousands* of currency units
   notes TEXT

2. intangible_categories   – lookup table just to add an indirection layer
   id INTEGER  PK
   name TEXT UNIQUE

3. allocation_components   – line items of the purchase-price allocation
   id INTEGER PK
   acquisition_id INTEGER   FK -> acquisitions(id)
   category_id    INTEGER   FK -> intangible_categories(id)
   component      TEXT       -- human-readable component name
   amount         REAL       -- in the same units as the parent acquisition

Foreign-key enforcement is activated so that the DB behaves coherently.
"""

###############################################################################
# Constants with the data that will be loaded into the database               #
###############################################################################

INTANGIBLE_CATEGORIES: List[str] = [
    "Net tangible assets",
    "In-process research and development",
    "Developed technology and know how",
    "Customer relationship",
    "Trade name",
    "Deferred income taxes",
    "Goodwill",
    # plus a couple of decoys
    "Contingent consideration",
    "Restructuring liability",
]

# (target_company, acquirer, acquisition_date, currency, total_estimated_purchase_price, notes)
ACQUISITIONS: List[Tuple[str, str, str, str, float, str]] = [
    (
        "AEG",  # <- THE one we care about
        "Hologic",
        "2006-05-02",
        "USD",
        31_300.0,  # in thousands
        "Acquisition of the detector maker AEG by Hologic.",
    ),
    (
        "Cytyc",  # distraction 1
        "Hologic",
        "2007-10-22",
        "USD",
        670_000.0,
        "Hologic + Cytyc example data – completely irrelevant to the Q.",
    ),
    (
        "BioTechCo",  # distraction 2
        "OtherCorp",
        "2005-08-14",
        "EUR",
        15_000.0,
        "Sample European biotech acquisition used as decoy.",
    ),
]

# Allocation components for each acquisition.  Dict keyed by the *target company*
ALLOCATION_COMPONENTS: Dict[str, List[Tuple[str, float]]] = {
    "AEG": [
        ("Net tangible assets acquired as of May 2 2006", 24_800.0),
        ("In-process research and development", 600.0),
        ("Developed technology and know how", 1_900.0),
        ("Customer relationship", 800.0),
        ("Trade name", 400.0),
        ("Deferred income taxes", -3_000.0),
        ("Goodwill", 5_800.0),
        # a totally irrelevant line just for noise
        ("Restructuring liability", 2_100.0),
    ],
    "Cytyc": [
        ("Net tangible assets", 120_000.0),
        ("Goodwill", 410_000.0),
        ("Customer relationship", 70_000.0),
        ("Trade name", 10_000.0),
        ("Deferred income taxes", -40_000.0),
        ("Contingent consideration", 100_000.0),
    ],
    "BioTechCo": [
        ("Net tangible assets", 5_500.0),
        ("Goodwill", 6_000.0),
        ("Developed technology and know how", 3_000.0),
        ("Deferred income taxes", -1_500.0),
    ],
}

###############################################################################
# Helper functions                                                            #
###############################################################################

def _ensure_dir(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

###############################################################################
# Main build routine                                                          #
###############################################################################

def build_database(db_path: str):
    """Create (or recreate) the SQLite DB at *db_path* and populate it."""

    # Start fresh for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    _ensure_dir(db_path)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE acquisitions (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            target_company TEXT NOT NULL,
            acquirer       TEXT NOT NULL,
            acquisition_date TEXT NOT NULL,
            currency TEXT NOT NULL,
            total_estimated_purchase_price REAL NOT NULL,
            notes TEXT
        );

        CREATE TABLE intangible_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE allocation_components (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            category_id    INTEGER,
            component      TEXT NOT NULL,
            amount         REAL NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id),
            FOREIGN KEY (category_id)    REFERENCES intangible_categories(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Populate lookup table for categories
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO intangible_categories (name) VALUES (?);",
        [(name,) for name in INTANGIBLE_CATEGORIES],
    )

    # Build mapping: category name -> id
    cur.execute("SELECT id, name FROM intangible_categories;")
    category_map: Dict[str, int] = {name.lower(): cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # 3. Insert acquisitions & their allocations
    # ------------------------------------------------------------------
    acq_id_map: Dict[str, int] = {}
    for (target, acquirer, date, currency, total_price, notes) in ACQUISITIONS:
        cur.execute(
            """
            INSERT INTO acquisitions (target_company, acquirer, acquisition_date, currency, total_estimated_purchase_price, notes)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (target, acquirer, date, currency, total_price, notes),
        )
        acq_id = cur.lastrowid
        acq_id_map[target] = acq_id

    # Insert allocation components per acquisition
    for target_company, components in ALLOCATION_COMPONENTS.items():
        acq_id = acq_id_map[target_company]
        rows: List[Tuple[int, int, str, float]] = []
        for comp_name, amount in components:
            cat_id = category_map.get(comp_name.lower())  # may be None for weird lines
            rows.append((acq_id, cat_id, comp_name, amount))
        cur.executemany(
            """
            INSERT INTO allocation_components (acquisition_id, category_id, component, amount)
            VALUES (?, ?, ?, ?);
            """,
            rows,
        )

    # ------------------------------------------------------------------
    conn.commit()
    conn.close()

###############################################################################
# CLI wrapper                                                                 #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB should be written."
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"[synthetic_db_generator_augmented] Database generated at {args.output}")

if __name__ == "__main__":
    main()
