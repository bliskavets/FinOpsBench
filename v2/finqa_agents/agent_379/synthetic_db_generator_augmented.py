import argparse
import sqlite3
from datetime import date
from typing import List, Tuple, Dict

"""
Augmented synthetic database generator for the Humana acquisition-assets example.

Fixes compared with the previous (buggy) version
------------------------------------------------
1. **Schema reset** – we explicitly *drop* the tables if they already exist so
   we can safely re-create them with the correct columns.  Previously, if a
   stale database already existed (e.g., created by an earlier step with a
   simpler schema), the script tried to insert rows containing an
   `acquisition_id` column that was missing – resulting in
   `sqlite3.OperationalError: table acquisition_assets has no column named
   acquisition_id`.
2. The remainder of the logic (multiple acquisitions, split tables, etc.) is
   unchanged – the focus here is simply to guarantee that the schema is
   correct every time the generator is executed.
"""

################################################################################
# Schema helpers
################################################################################

def drop_tables(conn: sqlite3.Connection) -> None:
    """Remove existing tables so we can start from a known good schema."""
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS acquisition_assets;
        DROP TABLE IF EXISTS acquisitions;
        DROP TABLE IF EXISTS asset_categories;
        """
    )
    conn.commit()


def create_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Table of acquisitions (high-level metadata)
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            target_name      TEXT    NOT NULL,
            acquisition_date TEXT    NOT NULL,   -- ISO YYYY-MM-DD
            purchase_price   REAL    NOT NULL,   -- in millions USD
            region           TEXT,
            notes            TEXT
        );
        """
    )

    # Normalised list of asset categories (forces joins later on)
    cur.execute(
        """
        CREATE TABLE asset_categories (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name  TEXT UNIQUE NOT NULL
        );
        """
    )

    # Individual line-items from footnotes
    cur.execute(
        """
        CREATE TABLE acquisition_assets (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id   INTEGER NOT NULL,
            category_id      INTEGER NOT NULL,
            asset_name       TEXT    NOT NULL,
            amount_thousands REAL    NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id),
            FOREIGN KEY (category_id)    REFERENCES asset_categories(id)
        );
        """
    )

    conn.commit()

################################################################################
# Data helpers
################################################################################

def seed_categories(cur) -> Dict[str, int]:
    categories = [
        "Cash",
        "Investments",
        "Receivables",
        "Property & Equipment",
        "Liabilities",
        "Intangibles",
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO asset_categories (category_name) VALUES (?)",
        [(c,) for c in categories],
    )
    cur.execute("SELECT id, category_name FROM asset_categories")
    return {name: cid for cid, name in cur.fetchall()}


def insert_acquisition(
    cur,
    target_name: str,
    acquisition_date: date,
    price_millions: float,
    region: str,
    notes: str = "",
) -> int:
    cur.execute(
        """
        INSERT INTO acquisitions (
            target_name, acquisition_date, purchase_price, region, notes
        ) VALUES (?, ?, ?, ?, ?)
        """,
        (target_name, acquisition_date.isoformat(), price_millions, region, notes),
    )
    return cur.lastrowid


def insert_assets(
    cur,
    acquisition_id: int,
    category_map: Dict[str, int],
    assets: List[Tuple[str, str, float]],
) -> None:
    """Insert multiple asset line-items for a single acquisition.

    Parameters
    ----------
    assets : List[(asset_name, category_name, amount_thousands)]
    """
    rows = [
        (acquisition_id, category_map[cat], name, amt) for name, cat, amt in assets
    ]
    cur.executemany(
        """
        INSERT INTO acquisition_assets (
            acquisition_id, category_id, asset_name, amount_thousands
        ) VALUES (?, ?, ?, ?)
        """,
        rows,
    )

################################################################################
# Populate with data
################################################################################

def populate_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1️⃣  Categories
    category_map = seed_categories(cur)

    # 2️⃣  Relevant acquisition – Ochsner Health Plan (2004-04-01)
    ochsner_id = insert_acquisition(
        cur,
        target_name="Ochsner Health Plan",
        acquisition_date=date(2004, 4, 1),
        price_millions=157.1,
        region="Louisiana / Gulf Coast",
        notes="Entry into new market with significant share",
    )
    ochsner_assets = [
        ("cash and cash equivalents", "Cash", 15270),
        ("investment securities", "Investments", 84527),
        ("premiums receivable and other current assets", "Receivables", 20616),
        ("property and equipment and other assets", "Property & Equipment", 6847),
        ("medical and other expenses payable", "Liabilities", -71063),
        ("other current liabilities", "Liabilities", -21604),
        ("other liabilities", "Liabilities", -82),
    ]
    insert_assets(cur, ochsner_id, category_map, ochsner_assets)

    # 3️⃣  Distractor acquisition – CarePlus (2005-02-16)
    careplus_id = insert_acquisition(
        cur,
        target_name="CarePlus Health Plans of Florida",
        acquisition_date=date(2005, 2, 16),
        price_millions=450.0,
        region="South Florida",
        notes="Strengthened Medicare market position",
    )
    careplus_assets = [
        ("cash and cash equivalents", "Cash", 48200),
        ("investment securities", "Investments", 130500),
        ("premiums receivable", "Receivables", 40400),
        ("property and equipment", "Property & Equipment", 9200),
        ("goodwill and intangibles", "Intangibles", 158000),
        ("medical expenses payable", "Liabilities", -110000),
        ("other current liabilities", "Liabilities", -35000),
    ]
    insert_assets(cur, careplus_id, category_map, careplus_assets)

    # 4️⃣  Another irrelevant acquisition – WellLife (fictional)
    welllife_id = insert_acquisition(
        cur,
        target_name="WellLife Insurance Co.",
        acquisition_date=date(2003, 7, 15),
        price_millions=95.3,
        region="Midwest",
        notes="Fictional distractor entry",
    )
    welllife_assets = [
        ("cash", "Cash", 7600),
        ("investment portfolio", "Investments", 56000),
        ("accounts receivable", "Receivables", 8900),
        ("property and equipment", "Property & Equipment", 15800),
        ("claims payable", "Liabilities", -40300),
        ("deferred tax liability", "Liabilities", -6200),
    ]
    insert_assets(cur, welllife_id, category_map, welllife_assets)

    conn.commit()

################################################################################
# Entrypoint
################################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance database with multiple acquisitions and split tables.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        # Start from a clean slate every time
        drop_tables(conn)
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
