import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# AUGMENTED SYNTHETIC DATABASE GENERATOR
# ---------------------------------------------------------------------------
# This generator expands the very compact schema that was used in the first
# iteration.  We purposefully split information across multiple related tables
# and add a set of realistic but ultimately *irrelevant* rows.  The goal is to
# increase the number of steps an agent has to take (and the surface for
# potential mistakes) while still keeping the ground-truth answer derivable.
# ---------------------------------------------------------------------------

DEFAULT_DB_PATH = "synthetic_finance.db"

# ------------------------------ SCHEMA BUILD -------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # High-level financial categories (e.g., revenue, operating, non-operating).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_categories (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    # Detailed income-statement items belong to exactly one category.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS income_statement_items (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            category_id     INTEGER NOT NULL,
            item_name       TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES financial_categories(id)
        );
        """
    )

    # Tax items are captured at a coarse level first …
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_items (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            description TEXT NOT NULL
        );
        """
    )

    # … and then possibly broken down into components (benefit / expense etc.).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_item_components (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            tax_item_id     INTEGER NOT NULL,
            component_type  TEXT NOT NULL,   -- e.g. "benefit", "expense"
            amount_millions REAL NOT NULL,
            FOREIGN KEY (tax_item_id) REFERENCES tax_items(id)
        );
        """
    )

    conn.commit()

# ----------------------------- DATA POPULATE ------------------------------

def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1️⃣  Insert financial categories
    categories = [
        ("revenue",),
        ("operating",),
        ("nonoperating",),
        ("financing",),
    ]
    cur.executemany("INSERT OR IGNORE INTO financial_categories(name) VALUES (?);", categories)

    # Helper – obtain category_id quickly
    cur.execute("SELECT id, name FROM financial_categories;")
    cat_lookup = {name: cid for cid, name in cur.fetchall()}

    # 2️⃣  Insert income-statement items (lots of distractors)
    income_rows = [
        # GAAP non-operating income/expense – *relevant* rows
        (2011, cat_lookup["nonoperating"], "nonoperating_income_gaap", -114.0),
        (2012, cat_lookup["nonoperating"], "nonoperating_income_gaap", -54.0),
        (2013, cat_lookup["nonoperating"], "nonoperating_income_gaap", 116.0),

        # Adjusted variants (irrelevant for the final answer)
        (2011, cat_lookup["nonoperating"], "nonoperating_income_adjusted", -113.0),
        (2012, cat_lookup["nonoperating"], "nonoperating_income_adjusted", -42.0),
        (2013, cat_lookup["nonoperating"], "nonoperating_income_adjusted", 7.0),

        # Revenue category – distractors
        (2013, cat_lookup["revenue"], "management_fees", 7500.0),
        (2013, cat_lookup["revenue"], "performance_fees", 900.0),
    ]
    cur.executemany(
        """
        INSERT INTO income_statement_items(year, category_id, item_name, amount_millions)
        VALUES (?, ?, ?, ?);
        """,
        income_rows,
    )

    # 3️⃣  Insert TAX items & their components
    tax_items = [
        (2011, "Deferred tax liability adjustment (state election)"),
        (2012, "Deferred tax liability revaluation – UK legislation"),
        # 👉 Relevant entry containing the keyword "charitable"
        (2013, "Tax benefit from charitable contribution"),
        # Additional 2013 entry to mislead
        (2013, "Deferred tax revaluation – market step-up"),
    ]
    cur.executemany("INSERT INTO tax_items(year, description) VALUES (?, ?);", tax_items)

    # Retrieve generated IDs so we can link components
    cur.execute("SELECT id, description FROM tax_items;")
    tax_id_lookup = {desc: tid for tid, desc in cur.fetchall()}

    tax_components = [
        # Components for 2011 entry (irrelevant)
        (tax_id_lookup["Deferred tax liability adjustment (state election)"], "benefit", 25.0),

        # Components for 2012 entry (irrelevant)
        (tax_id_lookup["Deferred tax liability revaluation – UK legislation"], "benefit", 30.0),

        # Components for *relevant* 2013 tax benefit
        (tax_id_lookup["Tax benefit from charitable contribution"], "benefit", 48.0),

        # Components for distracting 2013 tax entry
        (tax_id_lookup["Deferred tax revaluation – market step-up"], "benefit", 20.0),
    ]
    cur.executemany(
        "INSERT INTO tax_item_components(tax_item_id, component_type, amount_millions) VALUES (?, ?, ?);",
        tax_components,
    )

    conn.commit()

# --------------------------------  MAIN  ----------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Where to write the SQLite DB (default: synthetic_finance.db)")
    args = parser.parse_args()

    # Ensure the directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(args.output) as conn:
        create_schema(conn)
        populate_data(conn)
        print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
