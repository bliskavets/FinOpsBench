import argparse
import sqlite3
import os
import random

"""
synthetic_db_generator_augmented.py
-----------------------------------
A *richer* version of the synthetic database created in step-2.  The main idea
is to keep the crucial data points (short-term borrowings and total debt for
2019) intact while spreading the information across multiple related tables and
storing monetary values in thousands of USD instead of millions.  Additional
noise rows and tables are introduced to lengthen the reasoning path and create
potential distractions for an agentic model.

Schema
------
Table: categories
    category_id   INTEGER PRIMARY KEY AUTOINCREMENT
    name          TEXT    UNIQUE NOT NULL            -- e.g. "short-term borrowings"
    classification TEXT                               -- arbitrary label (noise)

Table: debt_entries
    entry_id      INTEGER PRIMARY KEY AUTOINCREMENT
    year          INTEGER NOT NULL
    category_id   INTEGER NOT NULL REFERENCES categories(category_id)
    amount_kusd   INTEGER NOT NULL                 -- amount expressed in *thousands* of USD
    currency      TEXT    NOT NULL DEFAULT 'USD'   -- always USD for simplicity

Table: fx_rates  (pure distraction – never used in the correct plan)
    fx_date       TEXT    NOT NULL                 -- YYYY-MM-DD
    from_ccy      TEXT    NOT NULL
    to_ccy        TEXT    NOT NULL
    rate          REAL    NOT NULL

Important values (all in thousands):
    2019, short-term borrowings     58.2  MUSD  →  58_200  kUSD
    2019, total debt             3 326.0  MUSD  →   3_326_000  kUSD

All other rows are filler.
"""

# ---------------------------------------------------------------------------
# Helper data
# ---------------------------------------------------------------------------

ESSENTIAL_ROWS = [
    # year,        category,                            amount in *thousands*
    (2019, "short-term borrowings",       58_200),
    (2019, "current portion of long-term debt", 40_400),
    (2019, "long-term debt",               2_907_300),
    (2019, "long-term debt 2013 related party", 320_100),
    (2019, "total debt",                   3_326_000),
    # 2018 (also useful but not required for the target question)
    (2018, "short-term borrowings",       54_300),
    (2018, "current portion of long-term debt", 406_600),
    (2018, "long-term debt",               2_967_400),
    (2018, "long-term debt 2013 related party", 384_300),
    (2018, "total debt",                   3_812_600),
]

# A junk list of random, irrelevant debt categories to pollute the DB.
NOISE_CATEGORIES = [
    "revolving credit facility",
    "secured notes",
    "equipment financing obligations",
    "operating lease liabilities",
    "contingent consideration",
]

random.seed(42)  # deterministic noise

# ---------------------------------------------------------------------------
# DB builder
# ---------------------------------------------------------------------------

def build_database(path: str):
    # Overwrite any existing DB with the same name.
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Schema
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE categories (
            category_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name           TEXT UNIQUE NOT NULL,
            classification TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE debt_entries (
            entry_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            category_id INTEGER NOT NULL REFERENCES categories(category_id),
            amount_kusd INTEGER NOT NULL,  -- stored in *thousands* of USD
            currency    TEXT    NOT NULL DEFAULT 'USD'
        );
        """
    )

    # Pure distraction: FX rates (never used).
    cur.execute(
        """
        CREATE TABLE fx_rates (
            fx_date   TEXT NOT NULL,
            from_ccy  TEXT NOT NULL,
            to_ccy    TEXT NOT NULL,
            rate      REAL NOT NULL
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate categories table (both essential and noise)
    # ---------------------------------------------------------------------
    unique_categories = {row[1] for row in ESSENTIAL_ROWS}.union(NOISE_CATEGORIES)

    category_id_map = {}
    for cat in sorted(unique_categories):
        cur.execute(
            "INSERT INTO categories (name, classification) VALUES (?, ?);",
            (cat, random.choice(["short-term", "long-term", "other"])),
        )
        category_id_map[cat] = cur.lastrowid

    # ---------------------------------------------------------------------
    # Populate debt_entries – essential rows first
    # ---------------------------------------------------------------------
    for year, cat, amt_kusd in ESSENTIAL_ROWS:
        cur.execute(
            """
            INSERT INTO debt_entries (year, category_id, amount_kusd, currency)
            VALUES (?, ?, ?, 'USD');
            """,
            (year, category_id_map[cat], amt_kusd),
        )

    # Add noise rows for random years / categories
    for dummy_year in (2016, 2017, 2020):
        for cat in NOISE_CATEGORIES:
            cur.execute(
                "INSERT INTO debt_entries (year, category_id, amount_kusd, currency) VALUES (?, ?, ?, 'USD');",
                (
                    dummy_year,
                    category_id_map[cat],
                    random.randint(10_000, 500_000),  # arbitrary thousands
                ),
            )

    # ---------------------------------------------------------------------
    # FX rates noise (USD→EUR etc.)
    # ---------------------------------------------------------------------
    for day in ("2019-09-30", "2020-09-30"):
        cur.execute(
            "INSERT INTO fx_rates (fx_date, from_ccy, to_ccy, rate) VALUES (?, 'USD', 'EUR', ?);",
            (day, random.uniform(0.8, 1.2)),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path of the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
