import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

# -------------------------------------------------------------
# Synthetic DB (augmented) – generator script
# -------------------------------------------------------------
# This augmented generator builds a noticeably richer schema than
# the minimal DB.  The goal is to introduce additional tables,
# categories and rows that are *not* required to compute the
# liquidity-drop answer, thereby increasing the reasoning depth
# for an agent.
# -------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    """Create an augmented finance schema with several inter-related tables."""
    cur = conn.cursor()

    # Category catalogue (e.g. liquidity, debt, equity …)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            category TEXT PRIMARY KEY,
            description TEXT
        );
        """
    )

    # Reference table for individual balance-sheet items
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL,
            FOREIGN KEY (category) REFERENCES categories(category)
        );
        """
    )

    # Actual numeric facts – split off from the item catalogue so
    # that answering the question takes at least one join/hop.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS balance_sheet_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount REAL NOT NULL,         -- amounts are in millions USD
            FOREIGN KEY (item_id) REFERENCES items(id)
        );
        """
    )

    # An entirely irrelevant table – exists purely as distraction.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS company_policies (
            policy_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            revision_year INTEGER,
            body TEXT
        );
        """
    )

    conn.commit()


def _insert_categories(cur: sqlite3.Cursor):
    cats: List[Tuple[str, str]] = [
        (
            "liquidity",
            "Cash, cash equivalents and other assets that can be quickly converted into cash",
        ),
        (
            "debt",
            "Short-term and long-term borrowings and notes payable",
        ),
        (
            "equity",
            "Shareholders' equity related line items",
        ),
        (
            "operating assets",
            "Assets tied to everyday operations (receivables, inventory, etc.)",
        ),
    ]
    cur.executemany("INSERT OR IGNORE INTO categories (category, description) VALUES (?, ?);", cats)


def _insert_items(cur: sqlite3.Cursor) -> Dict[str, int]:
    """Insert item catalogue rows and return a mapping name -> id."""
    item_rows: List[Tuple[str, str]] = [
        ("cash cash equivalents and marketable securities", "liquidity"),
        ("restricted cash", "liquidity"),
        ("short-term investments", "liquidity"),
        ("long-term debt", "debt"),
        ("short-term borrowings", "debt"),
        ("accounts receivable", "operating assets"),
        ("inventory", "operating assets"),
        ("common stock", "equity"),
        ("retained earnings", "equity"),
    ]
    cur.executemany("INSERT OR IGNORE INTO items (name, category) VALUES (?, ?);", item_rows)

    # Build and return the mapping
    cur.execute("SELECT id, name FROM items;")
    return {name: _id for _id, name in cur.fetchall()}


def _insert_balance_values(cur: sqlite3.Cursor, name_to_id: Dict[str, int]):
    """Seed the balance_sheet_values table with both relevant and noisy data."""
    rows: List[Tuple[int, int, float]] = []

    # --- Core numbers required for the task (liquidity) ----
    rows.extend(
        [
            # 2012 & 2013 liquidity values that determine the correct answer
            (name_to_id["cash cash equivalents and marketable securities"], 2012, 2590.8),
            (name_to_id["cash cash equivalents and marketable securities"], 2013, 1642.1),
        ]
    )

    # --- Additional (distractor) liquidity items but *only* for other years
    rows.extend(
        [
            (name_to_id["restricted cash"], 2011, 87.0),
            (name_to_id["restricted cash"], 2014, 92.5),
            (name_to_id["short-term investments"], 2014, 320.4),
        ]
    )

    # --- Debt figures (not needed for the question) ----
    rows.extend(
        [
            (name_to_id["long-term debt"], 2012, 2060.8),
            (name_to_id["long-term debt"], 2013, 1129.8),
            (name_to_id["short-term borrowings"], 2012, 172.1),
            (name_to_id["short-term borrowings"], 2013, 179.1),
        ]
    )

    # --- Operating assets (noise) ----
    rows.extend(
        [
            (name_to_id["accounts receivable"], 2012, 450.7),
            (name_to_id["accounts receivable"], 2013, 498.2),
            (name_to_id["inventory"], 2012, 220.3),
            (name_to_id["inventory"], 2013, 237.9),
        ]
    )

    # --- Equity line items (noise) ----
    rows.extend(
        [
            (name_to_id["common stock"], 2013, 50.0),
            (name_to_id["retained earnings"], 2013, 3100.0),
        ]
    )

    cur.executemany(
        "INSERT INTO balance_sheet_values (item_id, year, amount) VALUES (?, ?, ?);",
        rows,
    )


def _insert_irrelevant_policies(cur: sqlite3.Cursor):
    """Populate the `company_policies` table with irrelevant text rows."""
    policy_rows = [
        ("Share Repurchase Policy", 2011, "We may repurchase shares opportunistically based on market conditions."),
        ("Dividend Policy", 2013, "Our goal is a steady, sustainable dividend aligned with long-term earnings growth."),
        (
            "Cybersecurity Framework",
            2014,
            "The company adopts a multi-layer defence-in-depth approach covering prevention, detection and response.",
        ),
    ]
    cur.executemany(
        "INSERT INTO company_policies (title, revision_year, body) VALUES (?, ?, ?);",
        policy_rows,
    )


def populate_seed_data(conn: sqlite3.Connection):
    """Fill all tables with both the crucial and the distracting data."""
    cur = conn.cursor()
    _insert_categories(cur)
    name_to_id = _insert_items(cur)
    _insert_balance_values(cur, name_to_id)
    _insert_irrelevant_policies(cur)
    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic SQLite database for the liquidity-drop task."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite file (defaults to synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Start with a clean slate every time
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
