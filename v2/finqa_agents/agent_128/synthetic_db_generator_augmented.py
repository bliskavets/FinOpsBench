import argparse
import os
import random
import sqlite3

# ---------------- Schema Creation -----------------

def create_schema(conn: sqlite3.Connection):
    """Create a richer, multi-table schema for financial statement data."""
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category_id INTEGER,
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );

        /* Each numeric figure is stored in its own row so that the same item
           can have many yearly observations. */
        CREATE TABLE IF NOT EXISTS yearly_figures (
            figure_id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id   INTEGER NOT NULL,
            year      INTEGER NOT NULL,
            amount    REAL    NOT NULL,
            FOREIGN KEY (item_id) REFERENCES items(item_id)
        );

        /* Indexes to speed up typical lookup patterns that the tools will use. */
        CREATE INDEX IF NOT EXISTS idx_items_name ON items(name);
        CREATE INDEX IF NOT EXISTS idx_figures_item_year ON yearly_figures(item_id, year);
        """
    )
    conn.commit()


# ---------------- Data Population -----------------

def populate_reference_data(cur: sqlite3.Cursor):
    """Insert deterministic reference data for categories and items."""
    categories = ["Assets", "Liabilities", "Equity"]
    cur.executemany(
        "INSERT OR IGNORE INTO categories (name) VALUES (?);",
        [(c,) for c in categories],
    )

    # Map category name to id for convenience
    cur.execute("SELECT category_id, name FROM categories;")
    cat_map = {name: cid for cid, name in cur.fetchall()}

    items_with_category = [
        ("Cash & cash equivalents", "Assets"),
        ("Marketable securities", "Assets"),
        ("Accounts receivable", "Assets"),
        ("Short-term borrowings", "Liabilities"),  # NOTE: the target row
        ("Current portion of long-term debt", "Liabilities"),
        ("Long-term debt", "Liabilities"),
        ("Total debt", "Liabilities"),
        ("Shareholder equity", "Equity"),
        ("Retained earnings", "Equity"),
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO items (name, category_id) VALUES (?, ?);",
        [(name, cat_map[cat]) for name, cat in items_with_category],
    )


def populate_yearly_figures(cur: sqlite3.Cursor):
    """Fill the yearly_figures table with both signal and distractor data."""
    # Build a map of item names -> item_id so we can insert amounts.
    cur.execute("SELECT item_id, name FROM items;")
    item_id_map = {name: iid for iid, name in cur.fetchall()}

    random.seed(42)  # Deterministic noise

    years = [2012, 2013, 2014, 2015]

    # First: insert the *true* numbers that are required to answer the question
    target_amounts = {
        ("Short-term borrowings", 2013): 179.1,
        ("Short-term borrowings", 2014): 107.2,
    }

    for (item_name, yr), amt in target_amounts.items():
        cur.execute(
            "INSERT INTO yearly_figures (item_id, year, amount) VALUES (?, ?, ?);",
            (item_id_map[item_name], yr, amt),
        )

    # Next: insert plenty of irrelevant / distracting figures
    for item_name in item_id_map.keys():
        for yr in years:
            # Skip the rows we already inserted so we don't duplicate
            if (item_name, yr) in target_amounts:
                continue
            # Generate a pseudo-realistic random amount (millions)
            base = random.uniform(50, 2500)
            noise = random.uniform(-50, 50)
            amt = round(base + noise, 1)
            cur.execute(
                "INSERT INTO yearly_figures (item_id, year, amount) VALUES (?, ?, ?);",
                (item_id_map[item_name], yr, amt),
            )


# ---------------- Entrypoint -----------------

def build_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        cur = conn.cursor()
        populate_reference_data(cur)
        populate_yearly_figures(cur)
        conn.commit()
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite DB file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
