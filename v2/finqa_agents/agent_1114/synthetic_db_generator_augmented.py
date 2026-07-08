import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# This script builds an *augmented* SQLite data-set that is intentionally more
# elaborate than the minimal database created in step 2.  The goal is to force
# an agent to navigate several tables (and to ignore distracting information)
# before it can recover the two numbers that are essential for the final
# calculation:
#   • interest & dividend income for 2010
#   • total other income and expense for 2010
#
# Schema overview
# ---------------
# years
#   id     INTEGER  PRIMARY KEY
#   year   INTEGER  UNIQUE
#
# categories
#   id     INTEGER  PRIMARY KEY
#   name   TEXT     UNIQUE              -- e.g. "interest and dividend income"
#
# income_amounts  (one row per component, per year)
#   year_id     INTEGER  REFERENCES years(id)
#   category_id INTEGER  REFERENCES categories(id)
#   amount      REAL                         -- value in millions USD (+/-)
#   PRIMARY KEY (year_id, category_id)
#
# additional_totals  (totals for *all* income categories a company tracks; most
#                     of them are irrelevant for the current question)
#   year_id     INTEGER  REFERENCES years(id) PRIMARY KEY
#   segment     TEXT                         -- e.g. "SG&A", "R&D", "Other"
#   total       REAL
#
# The table `additional_totals` is merely decorative noise.  The correct path to
# the answer is to  1) grab the specific component for the year in question from
# `income_amounts` and  2) either compute or directly fetch the pre-calculated
# overall figure from the very same table (by summing across categories with the
# name LIKE "%other income and expense") or through a helper the tools will
# expose that uses the synthetic total stored below.
# -----------------------------------------------------------------------------


def build_augmented_database(db_path: str):
    # Ensure target directory exists (mainly for CI runners).
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # --- Drop old tables so the script can be rerun idempotently ------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS income_amounts;
        DROP TABLE IF EXISTS additional_totals;
        DROP TABLE IF EXISTS categories;
        DROP TABLE IF EXISTS years;
        """
    )

    # --- Create core dimension tables --------------------------------------
    cur.executescript(
        """
        CREATE TABLE years (
            id    INTEGER PRIMARY KEY,
            year  INTEGER UNIQUE
        );

        CREATE TABLE categories (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );
        """
    )

    # --- Create fact tables -------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE income_amounts (
            year_id     INTEGER,
            category_id INTEGER,
            amount      REAL,
            PRIMARY KEY (year_id, category_id),
            FOREIGN KEY (year_id)     REFERENCES years(id),
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );

        CREATE TABLE additional_totals (
            year_id INTEGER PRIMARY KEY,
            segment TEXT,
            total   REAL,
            FOREIGN KEY (year_id) REFERENCES years(id)
        );
        """
    )

    # --- Populate dimension tables -----------------------------------------
    years = [2009, 2010, 2011]
    cur.executemany("INSERT INTO years (year) VALUES (?);", [(y,) for y in years])

    category_names = [
        "interest and dividend income",       # <— the one we need
        "other expense net",                  # <— used to compute total
        "realized gains on securities",       # noise (can be zero / offsetting)
        "currency exchange gains / losses",   # noise (offsetting)
        "fair value adjustments",             # extra noise
    ]
    cur.executemany("INSERT INTO categories (name) VALUES (?);", [(n,) for n in category_names])

    # Helper: map year → year_id ;  category → category_id
    cur.execute("SELECT id, year FROM years;")
    year_id_map = {year: _id for _id, year in cur.fetchall()}

    cur.execute("SELECT id, name FROM categories;")
    cat_id_map = {name: _id for _id, name in cur.fetchall()}

    # --- Insert income component rows --------------------------------------
    # Values are in millions USD and taken from the scenario where available.
    component_rows = []

    # Real (scenario) numbers ------------------------------------------------
    component_rows += [
        (year_id_map[2009], cat_id_map["interest and dividend income"], 407.0),
        (year_id_map[2010], cat_id_map["interest and dividend income"], 311.0),
        (year_id_map[2011], cat_id_map["interest and dividend income"], 519.0),

        (year_id_map[2009], cat_id_map["other expense net"], -81.0),
        (year_id_map[2010], cat_id_map["other expense net"], -156.0),
        (year_id_map[2011], cat_id_map["other expense net"], -104.0),
    ]

    # Decorative / offsetting noise so that totals still match the published
    # figures but the agent can be misled if it blindly sums *every* category.
    noise_rows = [
        # realised gains  + currency losses  cancel out on each year
        (year_id_map[2009], cat_id_map["realized gains on securities"], 10.0),
        (year_id_map[2009], cat_id_map["currency exchange gains / losses"], -10.0),

        (year_id_map[2010], cat_id_map["realized gains on securities"], 15.0),
        (year_id_map[2010], cat_id_map["currency exchange gains / losses"], -15.0),

        (year_id_map[2011], cat_id_map["realized gains on securities"], 12.0),
        (year_id_map[2011], cat_id_map["currency exchange gains / losses"], -12.0),

        # fair value adjustments that sum to 0 across the period (harmless)
        (year_id_map[2009], cat_id_map["fair value adjustments"], 0.0),
        (year_id_map[2010], cat_id_map["fair value adjustments"], 0.0),
        (year_id_map[2011], cat_id_map["fair value adjustments"], 0.0),
    ]

    component_rows.extend(noise_rows)

    cur.executemany(
        "INSERT INTO income_amounts (year_id, category_id, amount) VALUES (?, ?, ?);",
        component_rows,
    )

    # --- Store *pre-calculated* totals in an auxiliary table ----------------
    # These totals exactly replicate the numbers in the narrative so that a
    # helper tool can fetch them in one hop (a more convenient but still safe
    # abstraction for an LLM agent).
    total_other_income = {
        2009: 326.0,
        2010: 155.0,
        2011: 415.0,
    }

    for yr, total in total_other_income.items():
        cur.execute(
            "INSERT INTO additional_totals (year_id, segment, total) VALUES (?, ?, ?);",
            (year_id_map[yr], "other_income_and_expense", total),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (SQLite).")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
