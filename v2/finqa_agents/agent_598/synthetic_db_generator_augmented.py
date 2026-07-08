import argparse
import os
import random
import sqlite3
from datetime import date, timedelta

"""
Augmented synthetic database generator for the acquisition-accounting scenario.
Compared with the minimal database, this version introduces:

1. A dedicated acquisitions table (with metadata),
2. An intangible_assets table that stores one row per asset *per acquisition*,
3. A separate asset_useful_life table.

The information needed to answer the target question – the yearly amortisation
expense for customer-related intangible assets – is now spread across several
rows and two joins:
    • two intangible_assets rows (amounts of 2 000 and 1 248)
    • one asset_useful_life row (11 years)

Plenty of unrelated rows are inserted as distractors.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
#                           SCHEMA DEFINITION
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. General information about each acquisition / business combination
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            acquisition_id     INTEGER PRIMARY KEY,
            name              TEXT NOT NULL,
            close_date        TEXT NOT NULL,      -- ISO date
            region            TEXT NOT NULL
        );
        """
    )

    # 2. Intangible assets acquired in each business combination
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS intangible_assets (
            ia_id             INTEGER PRIMARY KEY,
            acquisition_id    INTEGER NOT NULL,
            asset_type        TEXT NOT NULL,
            amount_thousands  REAL NOT NULL,

            FOREIGN KEY(acquisition_id) REFERENCES acquisitions(acquisition_id)
        );
        """
    )

    # 3. Useful lives / amortisation periods (applicable company-wide)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_useful_life (
            asset_type            TEXT PRIMARY KEY,
            amortization_years    INTEGER NOT NULL
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
#                           DATA GENERATION
# ---------------------------------------------------------------------------

REGIONS = ["APAC", "EMEA", "NCSA", "LATAM"]


def random_date(start_year: int = 2000, end_year: int = 2023) -> str:
    """Return ISO string for a random date within the given year range."""
    start = date(start_year, 1, 1)
    end = date(end_year, 12, 31)
    delta = end - start
    days = random.randint(0, delta.days)
    return (start + timedelta(days=days)).isoformat()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Step 1 – create ~6 acquisitions, two of which contain the asset we
    # care about. The rest are distractors.
    # ------------------------------------------------------------------
    acquisition_names = [
        "GPAP Philippines",      # will contain customer-related IA (our target)
        "Money Transfer Branches",
        "Discover Portfolio",
        "AlphaPay Mexico",
        "Futura Payments UK",
        "Midnight Express Canada",
    ]

    for idx, name in enumerate(acquisition_names, start=1):
        cur.execute(
            "INSERT INTO acquisitions (acquisition_id, name, close_date, region) VALUES (?, ?, ?, ?);",
            (idx, name, random_date(), random.choice(REGIONS))
        )

    # ------------------------------------------------------------------
    # Step 2 – intangible assets for each acquisition.
    # We make the path to the answer two-hop:
    #    1) find which acquisitions have the relevant asset_type,
    #    2) sum the individual amounts.
    # ------------------------------------------------------------------
    # Helper to insert rows
    def add_ia(acq_id, asset_type, amount):
        cur.execute(
            "INSERT INTO intangible_assets (acquisition_id, asset_type, amount_thousands) VALUES (?, ?, ?);",
            (acq_id, asset_type, amount)
        )

    # Target asset spread across two acquisitions (ids 1 and 3)
    add_ia(1, "customer-related intangible assets", 2000)
    add_ia(3, "customer-related intangible assets", 1248)

    # Other assets (distractors)
    asset_types_distractors = [
        "goodwill",
        "contract-based intangible assets",
        "trademark",
        "software",
        "leasehold improvements",
        "brand value",
    ]

    rng = random.Random(42)
    for acq_id in range(1, 7):
        for asset in asset_types_distractors:
            # Randomly decide whether to include the asset for this acquisition
            if rng.random() < 0.7:
                amount = round(rng.uniform(100, 5000), 1)
                add_ia(acq_id, asset, amount)

    # ------------------------------------------------------------------
    # Step 3 – useful lives table
    # ------------------------------------------------------------------
    useful_lives = [
        ("customer-related intangible assets", 11),
        ("contract-based intangible assets", 7),
        ("trademark", 5),
        ("software", 3),
        ("leasehold improvements", 8),
        ("goodwill", 0),   # non-amortisable
        ("brand value", 10),
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO asset_useful_life (asset_type, amortization_years) VALUES (?, ?);",
        useful_lives
    )

    conn.commit()


# ---------------------------------------------------------------------------
#                                   MAIN
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite DB")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Path of the SQLite database file to create")
    args = parser.parse_args()

    # (Re)create file from scratch
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()