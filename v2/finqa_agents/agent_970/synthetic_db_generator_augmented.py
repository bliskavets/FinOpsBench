import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

"""Augmented synthetic DB generator for the business-combination scenario.

The goal of this *augmented* version is to complicate the storage layout so
that solving the task requires navigating a richer schema while still keeping
all the information necessary to compute the requested percentage.

Main additions versus the minimal schema:
    • Separate summary-level and breakdown-level tables for intangible assets.
    • Dedicated dimension table for intangible asset categories, referenced by
      ID from the breakdown table – this forces an additional join step.
    • Extra tables (acquisition_cost_components, escrow_accounts) that are
      IRRELEVANT for the current task but add noise to the environment.
    • Several additional (distractor) acquisitions with their own intangible
      breakdowns so that an agent must identify the correct one.

Even though the schema is larger, the true answer (Sigma-C → 32 %) remains
reachable through the public toolkit that will be built on top of this DB.
"""

###############################################################################
# Schema helpers
###############################################################################


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Master table – one row per acquisition.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT    NOT NULL UNIQUE,
            fiscal_year   INTEGER NOT NULL,
            purchase_price_millions REAL NOT NULL
        );
        """
    )

    # Summary of acquired intangible assets (one-to-one with acquisition).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS intangible_assets_summary (
            acquisition_id       INTEGER PRIMARY KEY REFERENCES acquisitions(id),
            total_intangibles_millions REAL NOT NULL
        );
        """
    )

    # Dimension table – categories of intangible assets.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    # Detailed breakdown – many rows per acquisition.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS intangible_asset_breakdown (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL REFERENCES acquisitions(id),
            category_id    INTEGER NOT NULL REFERENCES asset_categories(id),
            value_millions REAL    NOT NULL
        );
        """
    )

    # Noise tables ----------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS acquisition_cost_components (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL REFERENCES acquisitions(id),
            cost_type      TEXT    NOT NULL,
            amount_millions REAL   NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS escrow_accounts (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL REFERENCES acquisitions(id),
            escrow_holder  TEXT    NOT NULL,
            amount_millions REAL   NOT NULL,
            release_year    INTEGER NOT NULL
        );
        """
    )

    conn.commit()

###############################################################################
# Data population helpers
###############################################################################


def _get_or_create_category(cur: sqlite3.Cursor, name: str) -> int:
    """Return the ID for *name* in asset_categories, inserting if absent."""
    cur.execute("SELECT id FROM asset_categories WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute("INSERT INTO asset_categories (name) VALUES (?);", (name,))
    return cur.lastrowid


def insert_acquisition(
    cur: sqlite3.Cursor,
    name: str,
    fiscal_year: int,
    purchase_price: float,
    total_intangibles: float,
    breakdown: List[Tuple[str, float]],  # list of (category, value)
) -> None:
    """Insert one acquisition plus its intangible information."""
    # master row
    cur.execute(
        """INSERT INTO acquisitions (name, fiscal_year, purchase_price_millions)
               VALUES (?, ?, ?);""",
        (name, fiscal_year, purchase_price),
    )
    acquisition_id = cur.lastrowid

    # summary
    cur.execute(
        """INSERT INTO intangible_assets_summary (acquisition_id, total_intangibles_millions)
               VALUES (?, ?);""",
        (acquisition_id, total_intangibles),
    )

    # breakdown rows
    for category_name, value in breakdown:
        cat_id = _get_or_create_category(cur, category_name)
        cur.execute(
            """INSERT INTO intangible_asset_breakdown (acquisition_id, category_id, value_millions)
                   VALUES (?, ?, ?);""",
            (acquisition_id, cat_id, value),
        )

    # ----- noise components (non-essential for the task) -----
    # We record one arbitrary cost component and (sometimes) an escrow entry.
    cur.execute(
        """INSERT INTO acquisition_cost_components (acquisition_id, cost_type, amount_millions)
               VALUES (?, ?, ?);""",
        (acquisition_id, "Legal, tax & accounting fees", round(purchase_price * 0.05, 3)),
    )

    if name == "Sigma-C":
        # Reflect the real escrow situation for Sigma-C
        cur.execute(
            """INSERT INTO escrow_accounts (acquisition_id, escrow_holder, amount_millions, release_year)
                   VALUES (?, ?, ?, ?);""",
            (acquisition_id, "Global Escrow Corp.", 2.05, 2008),
        )

###############################################################################
# Core population routine – insert Sigma-C + several distractor acquisitions
###############################################################################


def populate_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1) The target acquisition (Sigma-C)
    insert_acquisition(
        cur,
        name="Sigma-C",
        fiscal_year=2006,
        purchase_price=22.553,  # total purchase price in scenario (in millions)
        total_intangibles=6.0,
        breakdown=[
            ("Existing Technology", 3.9),
            ("Customer Relationships", 1.9),
            ("Trade Names", 0.2),
        ],
    )

    # 2) Distractor acquisitions --------------------------------------------------
    insert_acquisition(
        cur,
        name="AlphaTech",
        fiscal_year=2005,
        purchase_price=30.125,
        total_intangibles=8.0,
        breakdown=[
            ("Existing Technology", 4.5),
            ("Customer Relationships", 2.0),
            ("Patents", 1.5),
        ],
    )

    insert_acquisition(
        cur,
        name="BetaSoft",
        fiscal_year=2007,
        purchase_price=15.750,
        total_intangibles=10.0,
        breakdown=[
            ("Existing Technology", 6.5),
            ("Backlog", 2.0),
            ("Trade Names", 1.5),
        ],
    )

    insert_acquisition(
        cur,
        name="GammaSolutions",
        fiscal_year=2006,
        purchase_price=12.880,
        total_intangibles=5.0,
        breakdown=[
            ("Patents", 3.0),
            ("Trade Names", 1.0),
            ("Non-compete Agreements", 1.0),
        ],
    )

    conn.commit()

###############################################################################
# CLI entry point
###############################################################################


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh every time for reproducibility
    else:
        if not db_path.parent.exists():
            db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database successfully generated at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
