import argparse
import os
import sqlite3
import random
import itertools

"""
This augmented generator creates a richer schema compared to the basic version.
We now model:
 1. acquisitions  – master data of each M&A deal
 2. categories     – dictionary table for PPA line-item categories
 3. ppa_line_items – amounts per (acquisition, category)
Additional dummy acquisitions and categories are inserted so that the target
information (goodwill and total assets for the UCS Acquisition) is hidden in a
larger data set.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
#  DETERMINISTIC SAMPLE DATA  (kept small for reproducibility & testability)
# ---------------------------------------------------------------------------

TARGET_ACQUISITION = {
    "acquisition_id": 1,
    "name": "UCS Acquisition",
    "country": "Russia",
    "close_year": 2009,
}

# Other (distractor) acquisitions
DISTRACTOR_ACQUISITIONS = [
    (2, "Alpha Payments Takeover", "USA", 2011),
    (3, "Beta Processing Merge", "Germany", 2012),
    (4, "Gamma FinServ Buyout", "Japan", 2010),
]

# Category catalogue ( classification is purely illustrative )
CATEGORY_CATALOGUE = [
    (1, "total current assets", "asset"),
    (2, "goodwill", "asset"),
    (3, "customer-related intangible assets", "asset"),
    (4, "trademark", "asset"),
    (5, "property and equipment", "asset"),
    (6, "other long-term assets", "asset"),
    (7, "total assets acquired", "asset"),
    (8, "current liabilities", "liability"),
    (9, "notes payable", "liability"),
    (10, "deferred income taxes and other long-term liabilities", "liability"),
    (11, "total liabilities assumed", "liability"),
    (12, "net assets acquired", "asset"),
    # Extra irrelevant categories to increase noise
    (13, "restructuring reserve", "liability"),
    (14, "cash and cash equivalents", "asset"),
    (15, "contingent consideration", "liability"),
]

# Target PPA data (amounts are in thousands USD as in the source)
UCS_LINE_ITEMS = {
    "total current assets": 10657,
    "goodwill": 35431,
    "customer-related intangible assets": 16500,
    "trademark": 3100,
    "property and equipment": 19132,
    "other long-term assets": 13101,
    "total assets acquired": 97921,
    "current liabilities": -7245,
    "notes payable": -8227,
    "deferred income taxes and other long-term liabilities": -7449,
    "total liabilities assumed": -22921,
    "net assets acquired": 75000,
}

# Helper to generate random but reasonable values for distractors
random.seed(42)

def _fake_amount(is_liability: bool) -> int:
    base = random.randint(1_000, 40_000)
    return -base if is_liability else base


def create_db(path: str):
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE acquisitions (
            acquisition_id INTEGER PRIMARY KEY,
            acquisition_name TEXT NOT NULL,
            country TEXT,
            close_year INTEGER
        );

        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY,
            category_name TEXT NOT NULL UNIQUE,
            classification TEXT
        );

        CREATE TABLE ppa_line_items (
            line_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount INTEGER NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(acquisition_id),
            FOREIGN KEY (category_id)    REFERENCES categories(category_id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate acquisitions
    # ---------------------------------------------------------------------
    cur.execute(
        """INSERT INTO acquisitions (acquisition_id, acquisition_name, country, close_year)
               VALUES (:acquisition_id, :name, :country, :close_year)""",
        TARGET_ACQUISITION,
    )
    cur.executemany(
        "INSERT INTO acquisitions VALUES (?, ?, ?, ?)", DISTRACTOR_ACQUISITIONS
    )

    # ---------------------------------------------------------------------
    # Populate categories
    # ---------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO categories VALUES (?, ?, ?)", CATEGORY_CATALOGUE
    )

    # ---------------------------------------------------------------------
    # Populate PPA line items for the UCS Acquisition (truth data)
    # ---------------------------------------------------------------------
    for cat_name, amount in UCS_LINE_ITEMS.items():
        cur.execute("SELECT category_id FROM categories WHERE category_name = ?", (cat_name,))
        cat_id = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO ppa_line_items (acquisition_id, category_id, amount) VALUES (?,?,?)",
            (TARGET_ACQUISITION["acquisition_id"], cat_id, amount),
        )

    # ---------------------------------------------------------------------
    # Add random PPA items for distractor acquisitions (noise)
    # ---------------------------------------------------------------------
    distractor_cat_ids = [cid for cid, _, _ in CATEGORY_CATALOGUE]
    for acq_id, _, _, _ in DISTRACTOR_ACQUISITIONS:
        for cat_id in distractor_cat_ids:
            # 70% chance we create a record for this category to add sparsity
            if random.random() < 0.7:
                cur.execute(
                    "SELECT classification FROM categories WHERE category_id = ?", (cat_id,)
                )
                classification = cur.fetchone()[0]
                amount = _fake_amount(is_liability=(classification == "liability"))
                cur.execute(
                    "INSERT INTO ppa_line_items (acquisition_id, category_id, amount) VALUES (?,?,?)",
                    (acq_id, cat_id, amount),
                )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
#                                CLI ENTRY
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=DB_DEFAULT_PATH)
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
