import argparse
import sqlite3
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a richer SQLite database that stores contractual-obligation amounts
in a more granular, multi-table schema.  The design purposefully introduces
extra indirection (foreign keys, lookup tables, irrelevant noise rows, a SQL
view) so that an agent must navigate several hops to obtain the numbers that
matter for the question.

Schema overview:
1. categories(id PK, name, sector)
2. periods(id PK, label, sort_order)
3. contractual_obligations(category_id FK, period_id FK, amount, PRIMARY KEY)
4. obligation_totals  – a SQL VIEW that aggregates totals by category

The script is **idempotent**: it first drops the objects it is going to
(re)create so it can safely run even if the file already exists with a prior
schema from the minimal DB generator.  This solves the runtime error seen in
Step 5 where an older copy of `contractual_obligations` with a different
column layout was still present.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"  # keep same filename for simplicity


def create_database(path: str = DEFAULT_DB_PATH) -> None:
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Tear-down of pre-existing objects to avoid schema mismatch
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP VIEW  IF EXISTS obligation_totals;
        DROP TABLE IF EXISTS contractual_obligations;
        DROP TABLE IF EXISTS categories;
        DROP TABLE IF EXISTS periods;
        """
    )

    # ------------------------------------------------------------------
    # Core tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE categories (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            sector  TEXT
        );

        CREATE TABLE periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            label       TEXT UNIQUE NOT NULL,
            sort_order  INTEGER NOT NULL
        );

        CREATE TABLE contractual_obligations (
            category_id INTEGER NOT NULL,
            period_id   INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            PRIMARY KEY (category_id, period_id),
            FOREIGN KEY (category_id) REFERENCES categories(id),
            FOREIGN KEY (period_id)   REFERENCES periods(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Dimension data – periods
    # ------------------------------------------------------------------
    periods = [
        ("Less than 1 year", 0),
        ("1-3 years",         1),
        ("3-5 years",         2),
        ("More than 5 years", 3),
    ]
    cur.executemany(
        "INSERT INTO periods(label, sort_order) VALUES (?, ?);", periods
    )

    # ------------------------------------------------------------------
    # Dimension data – obligation categories
    # ------------------------------------------------------------------
    main_categories = [
        ("Property & Casualty",         "Insurance"),
        ("Life, Annuity & Disability", "Insurance"),
        ("Long-Term Debt",             "Financing"),
        ("Operating Lease",            "Operations"),
        ("Purchase Obligations",       "Procurement"),
    ]

    # Additional noise categories to mislead naïve agents
    noise_categories = [
        ("Short-Term Investments",      "Investment"),
        ("Equity Derivatives",          "Trading"),
        ("Consumer Mortgage Exposure",  "Lending"),
    ]

    cur.executemany(
        "INSERT INTO categories(name, sector) VALUES (?, ?);",
        main_categories + noise_categories,
    )

    # ------------------------------------------------------------------
    # Helper look-ups for FK IDs
    # ------------------------------------------------------------------
    def get_cat_id(name: str) -> int:
        cur.execute("SELECT id FROM categories WHERE name = ?;", (name,))
        res = cur.fetchone()
        if res is None:
            raise KeyError(f"Unknown category '{name}'")
        return res[0]

    def get_period_id(label: str) -> int:
        cur.execute("SELECT id FROM periods WHERE label = ?;", (label,))
        return cur.fetchone()[0]

    # ------------------------------------------------------------------
    # Fact table – contractual obligations (values in millions)
    # ------------------------------------------------------------------
    obligations_rows = []

    # 1) Property & Casualty (scenario numbers)
    pc_id = get_cat_id("Property & Casualty")
    obligations_rows.extend([
        (pc_id, get_period_id("Less than 1 year"), 5777),
        (pc_id, get_period_id("1-3 years"),        6150),
        (pc_id, get_period_id("3-5 years"),        3016),
        (pc_id, get_period_id("More than 5 years"),6942),
    ])

    # 2) Life, Annuity & Disability
    lad_id = get_cat_id("Life, Annuity & Disability")
    obligations_rows.extend([
        (lad_id, get_period_id("Less than 1 year"), 18037),
        (lad_id, get_period_id("1-3 years"),        37318),
        (lad_id, get_period_id("3-5 years"),        40255),
        (lad_id, get_period_id("More than 5 years"),186388),
    ])

    # 3) Long-Term Debt
    ltd_id = get_cat_id("Long-Term Debt")
    obligations_rows.extend([
        (ltd_id, get_period_id("Less than 1 year"), 536),
        (ltd_id, get_period_id("1-3 years"),        1288),
        (ltd_id, get_period_id("3-5 years"),        1613),
        (ltd_id, get_period_id("More than 5 years"),5656),
    ])

    # 4) Operating Lease
    ol_id = get_cat_id("Operating Lease")
    obligations_rows.extend([
        (ol_id, get_period_id("Less than 1 year"), 175),
        (ol_id, get_period_id("1-3 years"),        285),
        (ol_id, get_period_id("3-5 years"),        162),
        (ol_id, get_period_id("More than 5 years"),101),
    ])

    # 5) Purchase Obligations
    po_id = get_cat_id("Purchase Obligations")
    obligations_rows.extend([
        (po_id, get_period_id("Less than 1 year"), 1614),
        (po_id, get_period_id("1-3 years"),        120),
        (po_id, get_period_id("3-5 years"),        14),
        (po_id, get_period_id("More than 5 years"),16),
    ])

    # 6) Noise categories – pseudo-random values for distraction
    rng = random.Random(42)
    for noise_name, _ in noise_categories:
        cid = get_cat_id(noise_name)
        for period_lbl, _ in periods:
            obligations_rows.append(
                (cid, get_period_id(period_lbl), rng.randint(50, 5000))
            )

    # Insert all rows
    cur.executemany(
        """
        INSERT INTO contractual_obligations(category_id, period_id, amount)
        VALUES (?, ?, ?);
        """,
        obligations_rows,
    )

    # ------------------------------------------------------------------
    # Convenience SQL view – total obligations per category
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE VIEW obligation_totals AS
        SELECT c.id   AS category_id,
               SUM(co.amount) AS total_amount
        FROM   categories c
        JOIN   contractual_obligations co ON c.id = co.category_id
        GROUP  BY c.id;
        """
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="SQLite DB file to create (overwritten if exists)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
