#!/usr/bin/env python
"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a *larger* and more *normalized* SQLite database than the minimal
version.  The database now contains multiple tables that model share-count
information for various stock classes (Class A, Class B-1 … B-4, phantom
preferred, etc.), plus some intentionally irrelevant data (e.g. historical
share-price snapshots and corporate-action logs).  The relevant information
needed to answer the task

    "What is the percentage of Class B-3 common stock relative to the total of
     all Class B common stocks in 2009?"

is **still present**, but it is now buried in a more complex schema so that an
agent must perform additional hops to obtain it.

Run via

    python synthetic_db_generator_augmented.py --output synthetic_finance.db

If the file already exists it will be overwritten.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
#   Static data – this is entirely synthetic, *except* for the Class B counts
#   which replicate the original ground-truth numbers so that the final answer
#   remains 41.9 % for 2009.
# ---------------------------------------------------------------------------

# ( name, class_type )  – class_type ∈ {"A", "B", "PREFERRED"}
STOCK_CLASSES: List[Tuple[str, str]] = [
    # Class A common shares
    ("class a common stock", "A"),
    # Class B common shares (the ones we actually care about)
    ("class b-1 common stock", "B"),
    ("class b-2 common stock", "B"),
    ("class b-3 common stock", "B"),
    ("class b-4 common stock", "B"),
    # Irrelevant preferred/phantom classes to confuse poor agents ;-)
    ("series c preferred stock", "PREFERRED"),
    ("phantom incentive units", "PREFERRED"),
]

# share_count rows: (stock_class_name, year, shares_thousands)
SHARE_COUNTS: List[Tuple[str, int, float]] = [
    # ---- 2008 (noise) ----
    ("class b-1 common stock", 2008, 0.6),
    ("class b-2 common stock", 2008, 0.8),
    ("class b-3 common stock", 2008, 1.3),
    ("class b-4 common stock", 2008, 0.4),
    ("class a common stock",  2008, 65_000),
    # preferred noise
    ("series c preferred stock", 2008, 15.0),

    # ---- 2009 (ground truth year) ----
    ("class b-1 common stock", 2009, 0.6),
    ("class b-2 common stock", 2009, 0.8),
    ("class b-3 common stock", 2009, 1.3),
    ("class b-4 common stock", 2009, 0.4),
    ("class a common stock",  2009, 66_511),
    ("series c preferred stock", 2009, 15.0),
    ("phantom incentive units", 2009, 3.2),

    # ---- 2010 (carry-over + noise) ----
    ("class b-1 common stock", 2010, 0.6),
    ("class b-2 common stock", 2010, 0.8),
    ("class b-3 common stock", 2010, 1.3),
    ("class b-4 common stock", 2010, 0.4),
    ("class a common stock",  2010, 66_847),
    ("series c preferred stock", 2010, 15.0),
    # More irrelevant stuff to deepen the pitfall
    ("phantom incentive units", 2010, 3.2),
]

# Historical prices (pure distractor) – (stock_class_name, date_iso, price_usd)
SHARE_PRICES: List[Tuple[str, str, float]] = [
    ("class a common stock", "2009-12-31", 310.45),
    ("class b-3 common stock", "2009-12-31", 1_000.00),  # meaningless
]

# Corporate actions (another distractor)
CORPORATE_ACTIONS: List[Tuple[str, str, str]] = [
    ("2009-03-15", "class a common stock", "cash dividend $1.15"),
]

# ---------------------------------------------------------------------------
#   Schema definition helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Stock-class master table
    cur.execute(
        """
        CREATE TABLE stock_class (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT    NOT NULL UNIQUE,
            class_type   TEXT    CHECK(class_type IN ('A','B','PREFERRED'))
                       NOT NULL
        );
        """
    )

    # Normalised share-count table (FK → stock_class.id)
    cur.execute(
        """
        CREATE TABLE share_issuance (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            stock_class_id     INTEGER NOT NULL,
            year               INTEGER NOT NULL,
            shares_thousands   REAL    NOT NULL,
            FOREIGN KEY(stock_class_id) REFERENCES stock_class(id)
        );
        """
    )

    # Red-herring tables ----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE share_price_history (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            stock_class_id   INTEGER NOT NULL,
            price_date       TEXT    NOT NULL, -- ISO yyyy-mm-dd
            closing_price    REAL    NOT NULL,
            FOREIGN KEY(stock_class_id) REFERENCES stock_class(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE corporate_action (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            action_date      TEXT    NOT NULL,
            stock_class_id   INTEGER NOT NULL,
            description      TEXT    NOT NULL,
            FOREIGN KEY(stock_class_id) REFERENCES stock_class(id)
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert stock classes and keep a mapping name → id
    name_to_id: dict[str, int] = {}
    cur.executemany(
        "INSERT INTO stock_class (name, class_type) VALUES (?, ?);",
        STOCK_CLASSES,
    )
    conn.commit()

    for row in cur.execute("SELECT id, name FROM stock_class;"):
        name_to_id[row[1]] = row[0]

    # Insert share counts
    cur.executemany(
        """
        INSERT INTO share_issuance (stock_class_id, year, shares_thousands)
        VALUES (?, ?, ?);
        """,
        [
            (name_to_id[name], year, shares)
            for name, year, shares in SHARE_COUNTS
        ],
    )

    # Insert distraction tables -------------------------------------------
    cur.executemany(
        "INSERT INTO share_price_history (stock_class_id, price_date, closing_price) VALUES (?,?,?);",
        [
            (name_to_id[name], date, price)
            for name, date, price in SHARE_PRICES
        ],
    )

    cur.executemany(
        "INSERT INTO corporate_action (action_date, stock_class_id, description) VALUES (?,?,?);",
        [
            (date, name_to_id[name], desc)
            for date, name, desc in CORPORATE_ACTIONS
        ],
    )

    conn.commit()

# ---------------------------------------------------------------------------
#   CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target path for the SQLite database file.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # ensure clean rebuild
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_data(conn)

    print(f"Augmented synthetic DB created at {db_path.resolve()}")


if __name__ == "__main__":
    main()