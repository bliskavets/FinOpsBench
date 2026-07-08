import argparse
import os
import sqlite3
import random

"""
synthetic_db_generator_augmented.py
===================================
Creates a *richer* synthetic sqlite database that encodes the data needed to
answer the question about the variation in excluded restricted shares between
2016 and 2015 **but** buries it inside a more elaborate schema populated with
additional – mostly irrelevant – information.

Schema (ER-style)
-----------------
1. fiscal_years
      id            INTEGER  PK
      year          INTEGER  UNIQUE

2. share_categories
      id            INTEGER  PK
      category_name TEXT     UNIQUE      -- e.g. "Restricted", "Options & SARs"

3. exclusions
      id                       INTEGER  PK
      year_id                  INTEGER  FK → fiscal_years.id
      category_id              INTEGER  FK → share_categories.id
      excluded_shares_million  REAL      -- number of shares excluded (millions)

4. exclusions_meta   (pure distraction)
      exclusion_id   INTEGER  FK → exclusions.id
      note           TEXT

Only the combination of tables (1)+(2)+(3) is required to recover the needed
figures.  The *exclusions_meta* table exists solely to increase schema
complexity.
"""

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def _reset_db(db_path: str):
    """Remove pre-existing sqlite file so that reruns start fresh."""
    if os.path.exists(db_path):
        os.remove(db_path)


def _make_connection(db_path: str):
    return sqlite3.connect(db_path)


# -----------------------------------------------------------------------------
# Core builder
# -----------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    _reset_db(db_path)

    with _make_connection(db_path) as conn:
        cur = conn.cursor()

        # ------------------------------------------------------------------
        # Create tables
        # ------------------------------------------------------------------
        cur.executescript(
            """
            PRAGMA foreign_keys = ON;

            CREATE TABLE fiscal_years (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                year  INTEGER NOT NULL UNIQUE
            );

            CREATE TABLE share_categories (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                category_name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE exclusions (
                id                      INTEGER PRIMARY KEY AUTOINCREMENT,
                year_id                 INTEGER NOT NULL,
                category_id             INTEGER NOT NULL,
                excluded_shares_million REAL NOT NULL,
                FOREIGN KEY (year_id)    REFERENCES fiscal_years(id),
                FOREIGN KEY (category_id) REFERENCES share_categories(id)
            );

            -- Extra table that is *not* required for solving the task
            CREATE TABLE exclusions_meta (
                exclusion_id INTEGER PRIMARY KEY,
                note         TEXT,
                FOREIGN KEY (exclusion_id) REFERENCES exclusions(id)
            );
            """
        )

        # ------------------------------------------------------------------
        # Populate fiscal_years
        # ------------------------------------------------------------------
        years = [2013, 2014, 2015, 2016, 2017]
        cur.executemany("INSERT INTO fiscal_years (year) VALUES (?);", [(y,) for y in years])

        # Map {year -> id}
        cur.execute("SELECT id, year FROM fiscal_years;")
        year_id_map = {row[1]: row[0] for row in cur.fetchall()}

        # ------------------------------------------------------------------
        # Populate share_categories
        # ------------------------------------------------------------------
        categories = [
            "Restricted",           # <- the one that actually matters
            "Options & SARs",
            "Performance Units",
            "Common Stock",
            "Phantom Shares",      # noise
        ]
        cur.executemany(
            "INSERT INTO share_categories (category_name) VALUES (?);",
            [(c,) for c in categories],
        )
        cur.execute("SELECT id, category_name FROM share_categories;")
        cat_id_map = {row[1]: row[0] for row in cur.fetchall()}

        # ------------------------------------------------------------------
        # Insert exclusions data
        # ------------------------------------------------------------------
        rows = []

        # Relevant "Restricted" data (numbers derived from scenario)
        rows.append((year_id_map[2015], cat_id_map["Restricted"], 5.3))
        rows.append((year_id_map[2016], cat_id_map["Restricted"], 4.5))

        # Noise: add other years for "Restricted"
        rows.append((year_id_map[2014], cat_id_map["Restricted"], 0.0))
        rows.append((year_id_map[2017], cat_id_map["Restricted"], 2.1))

        # Noise: populate other categories with mostly random values
        for yr in years:
            for cat in ["Options & SARs", "Performance Units", "Common Stock", "Phantom Shares"]:
                val = round(random.uniform(0.1, 12.0), 1)
                rows.append((year_id_map[yr], cat_id_map[cat], val))

        cur.executemany(
            "INSERT INTO exclusions (year_id, category_id, excluded_shares_million) VALUES (?,?,?);",
            rows,
        )

        # ------------------------------------------------------------------
        # Populate exclusions_meta with meaningless chatter (distraction)
        # ------------------------------------------------------------------
        cur.execute("SELECT id FROM exclusions;")
        all_excl_ids = [rid for (rid,) in cur.fetchall()]
        meta_rows = [(rid, f"Autogen note #{rid}") for rid in all_excl_ids]
        cur.executemany(
            "INSERT INTO exclusions_meta (exclusion_id, note) VALUES (?,?);",
            meta_rows,
        )

        conn.commit()


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored (defaults to synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
