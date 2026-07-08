import argparse
import os
import sqlite3
from typing import List, Tuple

###############################################################################
# Helper functions                                                            #
###############################################################################

def _ensure_fresh_db(db_path: str) -> sqlite3.Connection:
    """Delete any existing DB file and return a fresh sqlite3 connection."""
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def _create_schema(conn: sqlite3.Connection) -> None:
    """Create a *richer* schema that purposefully splits information across
    multiple tables so that retrieving a single figure requires multiple hops.
    """
    cur = conn.cursor()

    # High-level grouping (e.g. “Reorganisation items”, “Interest expense”, …)
    cur.execute(
        """
        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT NOT NULL UNIQUE
        );
        """
    )

    # Each distinct disclosure line item lives here and links back to its
    # broader category.
    cur.execute(
        """
        CREATE TABLE line_items (
            item_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL,
            item_name    TEXT    NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );
        """
    )

    # Numerical amounts are separated from the textual metadata to introduce
    # another join in the retrieval path.  All amounts are stored in millions
    # of USD for consistency.
    cur.execute(
        """
        CREATE TABLE item_amounts (
            item_id       INTEGER NOT NULL,
            fiscal_year   INTEGER NOT NULL,
            amount_mn_usd REAL    NOT NULL,
            PRIMARY KEY (item_id, fiscal_year),
            FOREIGN KEY (item_id) REFERENCES line_items(item_id)
        );
        """
    )

    # Category-level subtotals – these *could* be derived, but we store them
    # explicitly so that agents may either compute or fetch them (choice of
    # path).  Again, more hops / more optionality.
    cur.execute(
        """
        CREATE TABLE category_totals (
            category_id   INTEGER NOT NULL,
            fiscal_year   INTEGER NOT NULL,
            total_mn_usd  REAL    NOT NULL,
            PRIMARY KEY (category_id, fiscal_year),
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );
        """
    )

    # A completely *irrelevant* table is added to increase noise.
    cur.execute(
        """
        CREATE TABLE fx_rates (
            currency TEXT PRIMARY KEY,
            rate_vs_usd REAL NOT NULL  -- year-end spot rate for illustration
        );
        """
    )

    conn.commit()


def _populate_reference_data(conn: sqlite3.Connection) -> None:
    """Insert the 2013 data required to solve the benchmark question plus
    additional years and categories to act as distractors.
    """
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1️⃣  Category set-up
    # ------------------------------------------------------------------
    categories: List[str] = [
        "Reorganisation items",
        "Interest expense",
        "Non-operating income / expense",
    ]
    cur.executemany("INSERT INTO categories (category_name) VALUES (?);", [(c,) for c in categories])

    # Helper to look up the auto-incremented IDs we just created
    cur.execute("SELECT category_id, category_name FROM categories;")
    cat_id_lookup = {name: cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # 2️⃣  Line items (only the *reorganisation* category matters for the QA)
    # ------------------------------------------------------------------
    reorg_items_2013: List[Tuple[str, float]] = [
        ("labor-related deemed claim", 1733),
        ("aircraft and facility financing renegotiations and rejections", 325),
        ("fair value of conversion discount", 218),
        ("professional fees", 199),
        ("other", 180),
    ]

    # A few bogus line items in a *different* category to distract agents
    interest_exp_items: List[Tuple[str, float]] = [
        ("cash interest expense", 850),
        ("capitalised interest", -40),  # negative because it is capitalised
    ]

    # Insert line_items rows and remember their IDs so that we can populate
    # `item_amounts` afterwards.
    line_item_id_map = {}

    def _insert_items(items: List[Tuple[str, float]], category_name: str):
        cid = cat_id_lookup[category_name]
        for item_name, _ in items:
            cur.execute(
                "INSERT INTO line_items (category_id, item_name) VALUES (?, ?);",
                (cid, item_name),
            )
            line_item_id_map[item_name] = cur.lastrowid

    _insert_items(reorg_items_2013, "Reorganisation items")
    _insert_items(interest_exp_items, "Interest expense")

    # ------------------------------------------------------------------
    # 3️⃣  Amounts – insert values for multiple fiscal years (noise)
    # ------------------------------------------------------------------
    item_amount_rows: List[Tuple[int, int, float]] = []  # (item_id, year, amount)

    # 2013 – truthy data
    for item_name, amount in reorg_items_2013:
        item_amount_rows.append((line_item_id_map[item_name], 2013, amount))

    # 2012 and 2014 – random-ish distraction values for the same line items
    for yr, scalar in [(2012, 0.7), (2014, 1.1)]:
        for item_name, amount in reorg_items_2013:
            item_amount_rows.append((line_item_id_map[item_name], yr, round(amount * scalar, 1)))

    # Add the interest expense bogus items for 2013 only
    for item_name, amount in interest_exp_items:
        item_amount_rows.append((line_item_id_map[item_name], 2013, amount))

    cur.executemany(
        "INSERT INTO item_amounts (item_id, fiscal_year, amount_mn_usd) VALUES (?, ?, ?);",
        item_amount_rows,
    )

    # ------------------------------------------------------------------
    # 4️⃣  Category-level totals (computed on the fly)
    # ------------------------------------------------------------------
    for cat_name in categories:
        cid = cat_id_lookup[cat_name]
        for yr in [2012, 2013, 2014]:
            cur.execute(
                """
                SELECT COALESCE(SUM(amount_mn_usd), 0)
                FROM item_amounts ia
                JOIN line_items li ON ia.item_id = li.item_id
                WHERE li.category_id = ? AND ia.fiscal_year = ?;
                """,
                (cid, yr),
            )
            total = cur.fetchone()[0]
            if total == 0:
                # Skip empty years (e.g. interest expense 2012/2014 not inserted)
                continue
            cur.execute(
                "INSERT INTO category_totals (category_id, fiscal_year, total_mn_usd) VALUES (?, ?, ?);",
                (cid, yr, total),
            )

    # ------------------------------------------------------------------
    # 5️⃣  FX rate noise table
    # ------------------------------------------------------------------
    fx_rows = [
        ("EUR", 1.13),
        ("JPY", 0.0091),
        ("GBP", 1.28),
        ("VEF", 0.00015),  # Venezuelan bolívar (pre-devaluation!)
    ]
    cur.executemany("INSERT INTO fx_rates (currency, rate_vs_usd) VALUES (?, ?);", fx_rows)

    conn.commit()

###############################################################################
# Entry-point                                                                 #
###############################################################################

def create_augmented_database(db_path: str = "synthetic_finance.db") -> None:
    conn = _ensure_fresh_db(db_path)
    try:
        _create_schema(conn)
        _populate_reference_data(conn)
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--db_path",
        "--output",  # legacy alias for backwards compatibility
        dest="db_path",
        default="synthetic_finance.db",
        help="Filesystem path where the SQLite DB will be created.",
    )
    args = parser.parse_args()

    create_augmented_database(args.db_path)


if __name__ == "__main__":
    main()
