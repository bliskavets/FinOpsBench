import argparse
import os
import sqlite3
from typing import List, Tuple

"""
Augmented Synthetic Database Generator
======================================
This *augmented* version of the generator introduces a richer relational
structure and additional, potentially distracting, data.  The same core facts
from the base environment are preserved, but they now reside in a multi–table
schema and are embedded among irrelevant rows and years, making the retrieval
path longer and more error-prone for an autonomous agent.

Schema (v2 – augmented):
    classifications
        id              INTEGER PRIMARY KEY
        code            TEXT UNIQUE NOT NULL      -- e.g. "CA", "NCA", "L", "E"
        description     TEXT NOT NULL             -- human readable label

    assets
        id                  INTEGER PRIMARY KEY
        name                TEXT NOT NULL         -- e.g. "cash"
        classification_id   INTEGER NOT NULL      -- FK → classifications(id)

    monetary_values
        id              INTEGER PRIMARY KEY
        asset_id        INTEGER NOT NULL         -- FK → assets(id)
        fiscal_year     INTEGER NOT NULL         -- e.g. 2011
        amount_millions INTEGER NOT NULL         -- numeric amount already in millions

Key design choices adding complexity:
    • Classification is now indirect (code → description).
    • The monetary_values table stores **multiple fiscal years**; only 2011 is
      relevant to the question, but other years contain distracting numbers.
    • Additional non-pertinent assets / liabilities are included so the agent
      must filter by classification *and* by year.
"""

# ---------------------------------------------------------------------------
# DATA DEFINITIONS -----------------------------------------------------------
# ---------------------------------------------------------------------------

CLASSIFICATIONS: List[Tuple[str, str]] = [
    ("CA", "current_asset"),
    ("NCA", "noncurrent_asset"),
    ("L", "liability"),
    ("E", "equity"),
    ("S", "summary"),
]

# Mapping: asset name → (classification_code, 2011 amount)
ASSETS_2011 = {
    "cash": ("CA", 116),
    "accounts receivable": ("CA", 278),
    "inventory": ("CA", 124),
    "other current assets": ("CA", 41),
    "property plant and equipment": ("NCA", 2549),
    "intangible assets subject to amortization": ("NCA", 166),
    "intangible assets 2014indefinite-lived": ("NCA", 5),
    "regulatory assets": ("NCA", 201),
    "other noncurrent assets": ("NCA", 58),
    "current liabilities": ("L", -401),
    "non-recourse debt": ("L", -1255),
    "deferred taxes": ("L", -558),
    "regulatory liabilities": ("L", -117),
    "other noncurrent liabilities": ("L", -195),
    "redeemable preferred stock": ("E", -18),
    "net identifiable assets acquired": ("S", 994),
    "goodwill": ("S", 2489),
    "net assets acquired": ("S", 3483),
}

# Fiscal years we will materialise (2010–2012). 2011 is the focal year.
YEARS = [2010, 2011, 2012]

# ---------------------------------------------------------------------------
# HELPER FUNCTIONS -----------------------------------------------------------
# ---------------------------------------------------------------------------

def _prepare_other_year_amount(base_amount: int, year: int) -> int:
    """Return a deterministic but non-trivial amount for years ≠ 2011."""
    if year == 2011:
        return base_amount  # the real figure
    # Create slight variations so they cannot be reused for 2011
    if year == 2010:
        return int(base_amount * 0.9)  # 10% lower
    if year == 2012:
        return int(base_amount * 1.1)  # 10% higher
    # Default fall-back (should not happen with current YEARS list)
    return base_amount

# ---------------------------------------------------------------------------
# MAIN DB CONSTRUCTION -------------------------------------------------------
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: str):
    # Start fresh so repeated invocations overwrite the file deterministically
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    # -------------------------------------------------------------------
    # Create tables
    # -------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE classifications (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT UNIQUE NOT NULL,
            description TEXT NOT NULL
        );

        CREATE TABLE assets (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            name                TEXT NOT NULL,
            classification_id   INTEGER NOT NULL,
            FOREIGN KEY(classification_id) REFERENCES classifications(id)
        );

        CREATE TABLE monetary_values (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id        INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY(asset_id) REFERENCES assets(id)
        );
        """
    )

    # -------------------------------------------------------------------
    # Populate classifications
    # -------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO classifications (code, description) VALUES (?, ?);",
        CLASSIFICATIONS,
    )

    # Helper: lookup classification id by code
    cur.execute("SELECT code, id FROM classifications;")
    code_to_id = {code: cid for code, cid in cur.fetchall()}

    # -------------------------------------------------------------------
    # Populate assets & monetary_values
    # -------------------------------------------------------------------
    for asset_name, (class_code, amount_2011) in ASSETS_2011.items():
        class_id = code_to_id[class_code]
        # Insert asset row
        cur.execute(
            "INSERT INTO assets (name, classification_id) VALUES (?, ?);",
            (asset_name, class_id),
        )
        asset_id = cur.lastrowid

        # Insert amounts for each year in YEARS
        for yr in YEARS:
            amt = _prepare_other_year_amount(amount_2011, yr)
            cur.execute(
                """
                INSERT INTO monetary_values (asset_id, fiscal_year, amount_millions)
                VALUES (?, ?, ?);
                """,
                (asset_id, yr, amt),
            )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# ENTRY-POINT ----------------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for AES scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)
    print(f"Augmented synthetic database successfully created at {args.output}")


if __name__ == "__main__":
    main()
