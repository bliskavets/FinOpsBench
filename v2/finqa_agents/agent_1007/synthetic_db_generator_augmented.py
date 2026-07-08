"""synthetic_db_generator_augmented.py

Augmented version of the synthetic database builder.  The purpose of this
script is to generate a *busier* schema with additional indirections and
noise so that an agent has to navigate through more hops (tables / fields) to
retrieve the two key numbers required to answer the question.

Key design choices that add complexity yet preserve answer-reachability:

1. Normalised dimension tables (`years`, `categories`, `accounting_methods`).
2. A `balances` fact table that stores the total period-end balance in
   *millions* of USD.
3. A `balance_components` table which breaks the total balance down by
   accounting method (e.g. "fair value", "historical cost").  Amounts can be
   stored in different units ("million", "billion"), forcing the consumer to
   pay attention to the `unit` column.
4. Irrelevant extra categories, years, and accounting methods are inserted to
   serve as potential distractors.

Despite the additional clutter, the essential data for the target category
("securities purchased under resale agreements", year 2010) and its fair-value
component remain present and internally consistent with the original minimal
schema.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path

################################################################################
# Helpers
################################################################################

def _safe_mkdir(file_path: str) -> None:
    """Ensure the parent directory for *file_path* exists."""
    Path(file_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

################################################################################
# Core builder
################################################################################

def build_augmented_db(db_path: str = "synthetic_finance.db") -> None:
    _safe_mkdir(db_path)

    # If there is an existing DB, blow it away so we always start fresh.
    if os.path.exists(db_path):
        os.remove(db_path)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # ------------------------------------------------------------------
        # Dimension tables
        # ------------------------------------------------------------------
        cur.executescript(
            """
            CREATE TABLE years (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                year    INTEGER UNIQUE NOT NULL
            );

            CREATE TABLE categories (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                name    TEXT UNIQUE NOT NULL
            );

            CREATE TABLE accounting_methods (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                method_code TEXT UNIQUE NOT NULL,   -- e.g. 'FV' for fair value
                description TEXT NOT NULL
            );
            """
        )

        # ------------------------------------------------------------------
        # Fact tables
        # ------------------------------------------------------------------
        cur.executescript(
            """
            CREATE TABLE balances (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                year_id         INTEGER NOT NULL,
                category_id     INTEGER NOT NULL,
                amount_million  REAL    NOT NULL,          -- units: million USD
                division        TEXT    NOT NULL DEFAULT 'JPMorgan Chase',
                FOREIGN KEY (year_id)     REFERENCES years(id),
                FOREIGN KEY (category_id) REFERENCES categories(id)
            );

            CREATE TABLE balance_components (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                balance_id    INTEGER NOT NULL,
                method_id     INTEGER NOT NULL,
                amount        REAL    NOT NULL,
                unit          TEXT    NOT NULL CHECK(unit IN ('million','billion')),
                FOREIGN KEY (balance_id)  REFERENCES balances(id),
                FOREIGN KEY (method_id)   REFERENCES accounting_methods(id)
            );
            """
        )

        # ------------------------------------------------------------------
        # Populate dimension tables
        # ------------------------------------------------------------------
        years = [2008, 2009, 2010, 2011]
        cur.executemany("INSERT INTO years (year) VALUES (?);", [(y,) for y in years])

        categories = [
            "securities purchased under resale agreements",  # target category
            "securities borrowed",
            "securities sold under repurchase agreements",
            "securities loaned",
            "equity derivatives margin loans",              # distractor
        ]
        cur.executemany("INSERT INTO categories (name) VALUES (?);", [(c,) for c in categories])

        accounting_methods = [
            ("FV", "Fair value option"),
            ("HC", "Historical cost / amortised cost"),
            ("MTM", "Mark-to-market"),                       # distractor
        ]
        cur.executemany(
            "INSERT INTO accounting_methods (method_code, description) VALUES (?, ?);",
            accounting_methods,
        )

        # Helper maps: human value ➔ surrogate key
        cur.execute("SELECT id, year FROM years;")
        year_id_map = {year: _id for _id, year in cur.fetchall()}

        cur.execute("SELECT id, name FROM categories;")
        cat_id_map = {name: _id for _id, name in cur.fetchall()}

        cur.execute("SELECT id, method_code FROM accounting_methods;")
        method_id_map = {code: _id for _id, code in cur.fetchall()}

        # ------------------------------------------------------------------
        # Insert balance rows (amounts in *millions*)
        # ------------------------------------------------------------------
        balance_rows = [
            # Target rows first
            (year_id_map[2010], cat_id_map["securities purchased under resale agreements"], 222_302),
            (year_id_map[2009], cat_id_map["securities purchased under resale agreements"], 195_328),
            # Additional – some relevant, some noise
            (year_id_map[2010], cat_id_map["securities borrowed"], 123_587),
            (year_id_map[2009], cat_id_map["securities borrowed"], 119_630),
            (year_id_map[2010], cat_id_map["equity derivatives margin loans"], 11_750),
            (year_id_map[2011], cat_id_map["securities loaned"], 9_442),
        ]
        cur.executemany(
            """
            INSERT INTO balances (year_id, category_id, amount_million, division)
            VALUES (?, ?, ?, 'JPMorgan Chase');
            """,
            balance_rows,
        )

        # ------------------------------------------------------------------
        # Build a lookup (year, category) ➔ balance_id to facilitate component rows
        # ------------------------------------------------------------------
        cur.execute("SELECT id, year_id, category_id FROM balances;")
        balance_lookup = {}
        for bal_id, yr_id, cat_id in cur.fetchall():
            # Reverse maps
            year_val = next(y for y, yid in year_id_map.items() if yid == yr_id)
            cat_val = next(c for c, cid in cat_id_map.items() if cid == cat_id)
            balance_lookup[(year_val, cat_val)] = bal_id

        # ------------------------------------------------------------------
        # Insert balance components – THIS is where the syntax error was before.
        # We now build the list *once* without any placeholder noise.
        # ------------------------------------------------------------------
        component_rows = [
            # Fair-value components for target + related categories (unit: billion)
            (balance_lookup[(2010, "securities purchased under resale agreements")], method_id_map["FV"], 20.3, "billion"),
            (balance_lookup[(2009, "securities purchased under resale agreements")], method_id_map["FV"], 20.5, "billion"),
            (balance_lookup[(2010, "securities borrowed")], method_id_map["FV"], 14.0, "billion"),
            (balance_lookup[(2009, "securities borrowed")], method_id_map["FV"], 7.0, "billion"),

            # Historical-cost portion for the 2010 target category (unit: million)
            (balance_lookup[(2010, "securities purchased under resale agreements")], method_id_map["HC"], 202_000, "million"),

            # Noise: mark-to-market slice for an unrelated category in 2010
            (balance_lookup[(2010, "equity derivatives margin loans")], method_id_map["MTM"], 1_275, "million"),
        ]

        cur.executemany(
            """
            INSERT INTO balance_components (balance_id, method_id, amount, unit)
            VALUES (?, ?, ?, ?);
            """,
            component_rows,
        )

        conn.commit()

################################################################################
# CLI wrapper
################################################################################

def main() -> None:  # noqa: D401
    """CLI entry-point: `python synthetic_db_generator_augmented.py --output my_db.db`"""
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path of the SQLite DB to create.",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)
    print(f"Augmented synthetic DB created at: {args.output}")


if __name__ == "__main__":
    main()
