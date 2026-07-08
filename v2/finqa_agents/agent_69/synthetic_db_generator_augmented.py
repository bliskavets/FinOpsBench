import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a **richer** SQLite database than the one produced by the basic
`synthetic_db_generator.py`.  The schema is intentionally more granular and
contains a mixture of relevant and irrelevant data so that an agent must
reason through several hops to obtain the correct figures.

The original tables (`intangible_assets`, `amortisation_schedule`) are **kept
for backward-compatibility** with the simple tools, but the information is now
also split across category-level tables that the *augmented* tools will use.

Schema (new / changed parts)
===========================
1. intangible_asset_categories
   id            INTEGER PRIMARY KEY AUTOINCREMENT
   name          TEXT UNIQUE NOT NULL               – human-readable category
   is_amortisable INTEGER NOT NULL CHECK(is_amortisable IN (0,1))

2. intangible_asset_balances
   id                 INTEGER PRIMARY KEY AUTOINCREMENT
   category_id        INTEGER NOT NULL              – FK to categories
   year               INTEGER NOT NULL
   cost_thousand      REAL NOT NULL                – gross carrying amount
   accumulated_thousand REAL NOT NULL              – accumulated amortisation
   FOREIGN KEY(category_id) REFERENCES intangible_asset_categories(id)

3. amortisation_expense
   id                 INTEGER PRIMARY KEY AUTOINCREMENT
   category_id        INTEGER NOT NULL              – FK to categories
   year               INTEGER NOT NULL
   expense_million    REAL NOT NULL                – annual amort. charge
   is_actual          INTEGER NOT NULL CHECK(is_actual IN (0,1))
   note               TEXT
   FOREIGN KEY(category_id) REFERENCES intangible_asset_categories(id)

4. (retained) intangible_assets / amortisation_schedule – exact same layout as
   the non-augmented version so that previously created tools still work.
"""

###############################################################################
#                                  DATA                                      #
###############################################################################

# Category master list (name, is_amortisable)
CATEGORIES = [
    ("Customer Base & Network Location", 1),
    ("Deferred Financing Costs", 1),
    ("Licenses & Other", 1),
    ("Goodwill", 0),  # non-amortisable, red herring
]

# Accumulated amortisation balances for year-end 2005 **per category** (in THOUSANDS)
ACCUM_BALANCES_2005 = {
    "Customer Base & Network Location": 590_000,
    "Deferred Financing Costs": 30_000,
    "Licenses & Other": 26_560,
    # Goodwill intentionally left out – it is not amortised.
}

# Annual amortisation charges (in millions) for 2006 & 2007 **per category**
AMORT_EXPENSE = {
    2006: {
        "Customer Base & Network Location": 160.0,
        "Deferred Financing Costs": 12.5,
        "Licenses & Other": 11.1,
    },
    2007: {
        "Customer Base & Network Location": 155.0,
        "Deferred Financing Costs": 12.0,
        "Licenses & Other": 11.3,
    },
    # Historical / noise years (actuals)
    2005: {
        "Customer Base & Network Location": 118.0,
        "Deferred Financing Costs": 10.0,
        "Licenses & Other": 8.0,
    },
}

###############################################################################
#                               BUILD DB                                     #
###############################################################################

def build_database(db_path: str | Path) -> None:
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()  # start fresh each time

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. BASIC TABLES (for compatibility) – same as in simple generator.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE intangible_assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            accumulated_thousand REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE amortisation_schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            amortisation_million REAL NOT NULL,
            is_actual INTEGER NOT NULL CHECK(is_actual IN (0,1)),
            note TEXT
        );
        """
    )

    # Insert aggregate facts identical to the earlier database -------------
    cur.execute(
        "INSERT INTO intangible_assets (year, accumulated_thousand) VALUES (?, ?);",
        (2005, 646_560),
    )

    cur.executemany(
        "INSERT INTO amortisation_schedule (year, amortisation_million, is_actual, note) VALUES (?, ?, ?, ?);",
        [
            (2005, 136.0, 1, "Actual amortisation expense"),
            (2004, 97.8, 1, "Actual amortisation expense"),
            (2006, 183.6, 0, "Expected amortisation expense"),
            (2007, 178.3, 0, "Expected amortisation expense"),
        ],
    )

    # ------------------------------------------------------------------
    # 2. AUGMENTED, DETAILED TABLES
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE intangible_asset_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            is_amortisable INTEGER NOT NULL CHECK(is_amortisable IN (0,1))
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE intangible_asset_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            cost_thousand REAL NOT NULL,
            accumulated_thousand REAL NOT NULL,
            FOREIGN KEY(category_id) REFERENCES intangible_asset_categories(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE amortisation_expense (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            expense_million REAL NOT NULL,
            is_actual INTEGER NOT NULL CHECK(is_actual IN (0,1)),
            note TEXT,
            FOREIGN KEY(category_id) REFERENCES intangible_asset_categories(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # 3. Populate category master
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO intangible_asset_categories (name, is_amortisable) VALUES (?, ?);",
        CATEGORIES,
    )

    # Helper: map names → IDs
    category_id_map = {
        name: row_id
        for name, row_id in (
            cur.execute("SELECT name, id FROM intangible_asset_categories;").fetchall()
        )
    }

    # ------------------------------------------------------------------
    # 4. Populate balances 2005
    # ------------------------------------------------------------------
    for cat_name, accum_thousand in ACCUM_BALANCES_2005.items():
        cat_id = category_id_map[cat_name]
        # Fake gross cost simply 4× accumulated for variety – not used in task.
        cost_thousand = accum_thousand * 4
        cur.execute(
            "INSERT INTO intangible_asset_balances (category_id, year, cost_thousand, accumulated_thousand) VALUES (?, ?, ?, ?);",
            (cat_id, 2005, cost_thousand, accum_thousand),
        )

    # Create some noise rows for previous years ----------------------------
    for cat_name in ["Customer Base & Network Location", "Deferred Financing Costs"]:
        cat_id = category_id_map[cat_name]
        cur.execute(
            "INSERT INTO intangible_asset_balances (category_id, year, cost_thousand, accumulated_thousand) VALUES (?, ?, ?, ?);",
            (cat_id, 2004, 1_000_000, 500_000),
        )

    # ------------------------------------------------------------------
    # 5. Populate amortisation_expense table
    # ------------------------------------------------------------------
    amort_rows = []
    for yr, per_cat in AMORT_EXPENSE.items():
        for cat_name, exp in per_cat.items():
            cat_id = category_id_map[cat_name]
            is_actual = 1 if yr <= 2005 else 0  # 2006+ are forecasts
            amort_rows.append((cat_id, yr, exp, is_actual, "Auto-generated"))

    cur.executemany(
        "INSERT INTO amortisation_expense (category_id, year, expense_million, is_actual, note) VALUES (?, ?, ?, ?, ?);",
        amort_rows,
    )

    conn.commit()
    conn.close()

###############################################################################
#                                  CLI                                       #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser("Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination file for the SQLite database.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic finance database created at '{args.output}'.")


if __name__ == "__main__":
    main()
