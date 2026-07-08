import argparse
import sqlite3
from typing import List, Tuple

# --------------------------------------------------------------------------------------
# Augmented synthetic DB generator for the Basel-III adjustment question.
# --------------------------------------------------------------------------------------
# The goal of this *augmented* generator is to make the database structure richer and
# slightly more misleading, while still maintaining a clear (albeit longer) path to the
# information that is required to answer the question.
#
# Design choices for added complexity:
# 1.  Split the previous single table into three related tables:
#     a) adjustment_categories          – high-level grouping (e.g., "Basel III adjustments")
#     b) adjustments                    – individual adjustments.  Each row references a
#        category and is static across years.
#     c) adjustment_amounts             – year-specific numeric values for each adjustment.
#        This allows the same adjustment to have different magnitudes in different years.
# 2.  Populate several *decoy* categories and adjustments (goodwill, intangibles, etc.)
#     to increase the search space.
# 3.  Fill data for multiple years (2011-2015).  Only the 2013 entries for two specific
#     adjustments are needed to compute the answer (1474 + 1780 = 3254).
# --------------------------------------------------------------------------------------

# -------------------------------------------------------------------------
# Helper data used for populating the database
# -------------------------------------------------------------------------
CATEGORIES: List[str] = [
    "Basel III adjustments",
    "Basel I adjustments",
    "Other regulatory adjustments",
]

# Adjustments we will create: (description, category_name)
ADJUSTMENTS: List[Tuple[str, str]] = [
    # --- TARGET ADJUSTMENTS (needed to answer the question) ---
    (
        "adjustments related to aoci for afs securities and defined benefit pension and opeb plans",
        "Basel III adjustments",
    ),
    (
        "add back of basel i deductions",
        "Basel III adjustments",
    ),
    # --- Decoy adjustments ---
    ("goodwill deduction", "Other regulatory adjustments"),
    ("intangibles amortization adjustment", "Other regulatory adjustments"),
    ("expected credit loss provision add-back", "Basel I adjustments"),
]

# Amounts by (description, year) -> amount_millions.  We will populate a realistic
# set of numbers.  For non-target years we use arbitrary values that are *not* equal
# to the 2013 numbers to avoid easy shortcuts.
AMOUNTS_BY_YEAR = {
    # TARGET ADJUSTMENTS
    (
        "adjustments related to aoci for afs securities and defined benefit pension and opeb plans",
        2011,
    ): 1230,
    (
        "adjustments related to aoci for afs securities and defined benefit pension and opeb plans",
        2012,
    ): 1395,
    (
        "adjustments related to aoci for afs securities and defined benefit pension and opeb plans",
        2013,
    ): 1474,  # <-- relevant
    (
        "adjustments related to aoci for afs securities and defined benefit pension and opeb plans",
        2014,
    ): 1501,
    (
        "adjustments related to aoci for afs securities and defined benefit pension and opeb plans",
        2015,
    ): 1520,

    (
        "add back of basel i deductions",
        2011,
    ): 1650,
    (
        "add back of basel i deductions",
        2012,
    ): 1715,
    (
        "add back of basel i deductions",
        2013,
    ): 1780,  # <-- relevant
    (
        "add back of basel i deductions",
        2014,
    ): 1802,
    (
        "add back of basel i deductions",
        2015,
    ): 1810,

    # DECOY ADJUSTMENTS (only need *some* data – they are irrelevant)
    ("goodwill deduction", 2013): -2500,
    ("goodwill deduction", 2014): -2550,
    ("intangibles amortization adjustment", 2013): -320,
    ("intangibles amortization adjustment", 2014): -300,
    ("expected credit loss provision add-back", 2013): 600,
    ("expected credit loss provision add-back", 2012): 580,
}


# -------------------------------------------------------------------------
# Database creation logic
# -------------------------------------------------------------------------

def create_augmented_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Drop tables if they already exist – ensures idempotency
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS adjustment_amounts;
        DROP TABLE IF EXISTS adjustments;
        DROP TABLE IF EXISTS adjustment_categories;
        """
    )

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE adjustment_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE adjustments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT UNIQUE NOT NULL,
            category_id INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES adjustment_categories(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE adjustment_amounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            adjustment_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (adjustment_id) REFERENCES adjustments(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate adjustment_categories
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO adjustment_categories (name) VALUES (?)",
        [(name,) for name in CATEGORIES],
    )

    # Map category names -> IDs for FK insertion
    cur.execute("SELECT id, name FROM adjustment_categories")
    category_map = {name: id_ for id_, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate adjustments table
    # ------------------------------------------------------------------
    for desc, cat_name in ADJUSTMENTS:
        cur.execute(
            "INSERT INTO adjustments (description, category_id) VALUES (?, ?)",
            (desc, category_map[cat_name]),
        )

    # Map adjustment description -> ID for populating amounts
    cur.execute("SELECT id, description FROM adjustments")
    adjust_map = {desc: id_ for id_, desc in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate adjustment_amounts table
    # ------------------------------------------------------------------
    for (desc, yr), amount in AMOUNTS_BY_YEAR.items():
        cur.execute(
            "INSERT INTO adjustment_amounts (adjustment_id, fiscal_year, amount_millions) VALUES (?, ?, ?)",
            (adjust_map[desc], yr, amount),
        )

    conn.commit()
    conn.close()


# -------------------------------------------------------------------------
# CLI entrypoint
# -------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate *augmented* synthetic SQLite DB for Basel adjustment question",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite DB",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
