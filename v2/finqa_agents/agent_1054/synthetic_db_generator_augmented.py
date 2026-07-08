import argparse
import sqlite3

"""
Augmented Synthetic Database Generator (fixed version)
======================================================
This script creates a **fresh** SQLite database that models several
technology-sector business combinations.  The information required to answer
our target question (the yearly amortisation expense for *Marketo trademarks*)
is present but buried in a richer schema and accompanied by distractors.

Important bug-fixes versus the previous revision
-----------------------------------------------
1. The earlier version re-used the *same* `synthetic_finance.db` file that the
   **basic** generator had already created.  Because that file already
   contained a table named `intangible_assets` *without* an `asset_id` column,
   the `INSERT` statements that referenced `asset_id` failed with
   `sqlite3.OperationalError: table intangible_assets has no column named
   asset_id`.

2. To avoid schema collisions we now:
   • create a *new* database file by default (`synthetic_finance_augmented.db`),
     and
   • defensively drop any old tables if they exist before defining the new
     schema (this also helps if a caller forces us to overwrite an existing
     path).
"""

DEFAULT_DB_PATH = "synthetic_finance_augmented.db"

# -----------------------------------------------------------------------------
# Schema helpers
# -----------------------------------------------------------------------------

def drop_existing_tables(cur: sqlite3.Cursor) -> None:
    """Remove old tables if they exist so that the schema is always clean."""

    tables = [
        "acquisition_assets",
        "amortisation_policies",
        "intangible_assets",
        "asset_categories",
        "acquisitions",
    ]
    for tbl in tables:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Ensure a clean slate first
    drop_existing_tables(cur)

    # Create fresh schema (with `asset_id` as requested)
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE acquisitions (
            acquisition_id   INTEGER PRIMARY KEY,
            acquirer_name    TEXT NOT NULL,
            target_name      TEXT NOT NULL,
            close_date       TEXT NOT NULL    -- ISO YYYY-MM-DD
        );

        CREATE TABLE asset_categories (
            category_id    INTEGER PRIMARY KEY,
            category_name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE intangible_assets (
            asset_id                    INTEGER PRIMARY KEY,
            asset_name                  TEXT NOT NULL,
            category_id                 INTEGER NOT NULL,
            acquisition_value_thousands INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES asset_categories(category_id)
        );

        CREATE TABLE amortisation_policies (
            asset_id           INTEGER PRIMARY KEY,
            method             TEXT NOT NULL,
            useful_life_years  INTEGER,
            FOREIGN KEY (asset_id) REFERENCES intangible_assets(asset_id)
        );

        CREATE TABLE acquisition_assets (
            acquisition_id  INTEGER NOT NULL,
            asset_id        INTEGER NOT NULL,
            PRIMARY KEY (acquisition_id, asset_id),
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(acquisition_id),
            FOREIGN KEY (asset_id)       REFERENCES intangible_assets(asset_id)
        );
        """
    )

    conn.commit()

# -----------------------------------------------------------------------------
# Data population helpers
# -----------------------------------------------------------------------------

def populate_reference_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1️⃣  Asset categories
    categories = [
        (1, "Customer Relationships"),
        (2, "Technology"),
        (3, "Contractual"),
        (4, "Legal"),
        (5, "Brand"),
    ]
    cur.executemany("INSERT INTO asset_categories VALUES (?, ?);", categories)

    # 2️⃣  Acquisitions (Marketo plus decoy deals)
    acquisitions = [
        (1, "Adobe Inc.", "Marketo", "2018-10-31"),
        (2, "Adobe Inc.", "Magento Commerce", "2018-06-19"),
        (3, "Salesforce, Inc.", "MuleSoft", "2018-05-01"),
    ]
    cur.executemany("INSERT INTO acquisitions VALUES (?, ?, ?, ?);", acquisitions)

    conn.commit()


def populate_assets(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Helper: translate category name ➜ id
    def cat_id(name: str) -> int:
        (cid,) = cur.execute(
            "SELECT category_id FROM asset_categories WHERE category_name = ?;", (name,)
        ).fetchone()
        return cid

    # Intangible asset rows (IDs chosen to be unique and group by acquisition)
    assets = [
        # ——— Marketo acquisition (acquisition_id = 1) ———
        (101, "Customer Contracts and Relationships", cat_id("Customer Relationships"), 576_900),
        (102, "Purchased Technology",                 cat_id("Technology"),            444_500),
        (103, "Backlog",                               cat_id("Contractual"),           105_800),
        (104, "Non-Competition Agreements",           cat_id("Legal"),                 12_100),
        (105, "Trademarks",                            cat_id("Brand"),                328_500),

        # ——— Magento Commerce acquisition (acquisition_id = 2) ———
        (201, "Magento Platform",                      cat_id("Technology"),            590_000),
        (202, "Magento Brand",                         cat_id("Brand"),                210_000),

        # ——— MuleSoft acquisition (acquisition_id = 3) ———
        (301, "Anypoint Platform IP",                  cat_id("Technology"),            820_000),
        (302, "MuleSoft Trademarks",                   cat_id("Brand"),                150_000),
    ]
    cur.executemany(
        """
        INSERT INTO intangible_assets (asset_id, asset_name, category_id, acquisition_value_thousands)
        VALUES (?, ?, ?, ?);
        """,
        assets,
    )

    # Amortisation policies – includes distractors
    policies = [
        # Marketo assets
        (101, "straight-line", 11),
        (102, "straight-line", 7),
        (103, "straight-line", 2),
        (104, "straight-line", 2),
        (105, "straight-line", 9),
        # Magento Commerce (decoy)
        (201, "straight-line", 8),
        (202, "straight-line", 10),
        # MuleSoft (decoy)
        (301, "straight-line", 6),
        (302, "straight-line", 12),
    ]
    cur.executemany(
        "INSERT INTO amortisation_policies (asset_id, method, useful_life_years) VALUES (?, ?, ?);",
        policies,
    )

    # Link table: which assets belong to which acquisition
    links = [
        # Marketo
        (1, 101), (1, 102), (1, 103), (1, 104), (1, 105),
        # Magento Commerce
        (2, 201), (2, 202),
        # MuleSoft
        (3, 301), (3, 302),
    ]
    cur.executemany(
        "INSERT INTO acquisition_assets (acquisition_id, asset_id) VALUES (?, ?);",
        links,
    )

    conn.commit()

# -----------------------------------------------------------------------------
# Main entry-point
# -----------------------------------------------------------------------------

def main(db_path: str = DEFAULT_DB_PATH) -> None:
    conn = sqlite3.connect(db_path)
    create_schema(conn)
    populate_reference_data(conn)
    populate_assets(conn)
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite database for finance QA tasks (bug-fixed)."
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path of the SQLite database file to create or overwrite.",
    )
    args = parser.parse_args()

    main(args.output)
