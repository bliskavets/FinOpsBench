import argparse
import sqlite3
from random import randint, choice, random

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* database generator deliberately makes the schema more
normalized (and therefore more complex to navigate) than the simple version
used in step-2.  The essential information required to answer the question is
still present, but it is now split across three related tables and mixed with
additional, distracting data.

Schema
======
1. fiscal_years
      id          INTEGER  PRIMARY-KEY AUTOINCREMENT
      year        INTEGER  -- e.g., 2017

2. categories
      id          INTEGER  PRIMARY-KEY AUTOINCREMENT
      name        TEXT     -- e.g., "beginning_balance", "expense"

3. rollforward_values
      id              INTEGER  PRIMARY-KEY AUTOINCREMENT
      fiscal_year_id  INTEGER  REFERENCES fiscal_years(id)
      category_id     INTEGER  REFERENCES categories(id)
      amount_dollars  INTEGER  --   *** stored in actual dollars ***

4. operating_segments  (irrelevant noise)
      id          INTEGER  PRIMARY KEY AUTOINCREMENT
      segment     TEXT

5. segment_metrics     (irrelevant noise)
      id               INTEGER  PRIMARY KEY AUTOINCREMENT
      segment_id       INTEGER  REFERENCES operating_segments(id)
      metric           TEXT
      value            REAL

Important implementation notes
------------------------------
*  The *real* numbers we care about (beginning balances for 2017-2015) are
   stored in **dollars** (i.e., the thousands value from the filing multiplied
   by 1,000).
*  Additional years and categories are inserted to mislead a naïve agent.
*  Extra tables/rows unrelated to the problem statement add further clutter.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_tables(cur: sqlite3.Cursor):
    cur.executescript(
        """
        DROP TABLE IF EXISTS rollforward_values;
        DROP TABLE IF EXISTS categories;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS segment_metrics;
        DROP TABLE IF EXISTS operating_segments;

        /* Core, normalized schema */
        CREATE TABLE fiscal_years (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year   INTEGER UNIQUE
        );

        CREATE TABLE categories (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT UNIQUE
        );

        CREATE TABLE rollforward_values (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id  INTEGER,
            category_id     INTEGER,
            amount_dollars  INTEGER,
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id),
            FOREIGN KEY(category_id)    REFERENCES categories(id)
        );

        /* Smoke-screen tables (unrelated to the task) */
        CREATE TABLE operating_segments (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            segment   TEXT UNIQUE
        );

        CREATE TABLE segment_metrics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id  INTEGER,
            metric      TEXT,
            value       REAL,
            FOREIGN KEY(segment_id) REFERENCES operating_segments(id)
        );
        """
    )


def _seed_core_data(cur: sqlite3.Cursor):
    # --------------------------------------------------------------------------------
    # Insert fiscal years – not just the three we need, but a few extras for noise.
    # --------------------------------------------------------------------------------
    all_years = [2013, 2014, 2015, 2016, 2017, 2018]
    cur.executemany("INSERT INTO fiscal_years(year) VALUES (?)", [(y,) for y in all_years])

    # --------------------------------------------------------------------------------
    # Insert categories (include many that are irrelevant)
    # --------------------------------------------------------------------------------
    categories = [
        "beginning_balance",
        "expense",
        "ending_balance",
        "adjustments",
        "write_offs",
    ]
    cur.executemany("INSERT INTO categories(name) VALUES (?)", [(c,) for c in categories])

    # Build helper maps {name -> id}
    cur.execute("SELECT id, year FROM fiscal_years")
    year_id_map = {year: fid for fid, year in cur.fetchall()}

    cur.execute("SELECT id, name FROM categories")
    cat_id_map = {name: cid for cid, name in cur.fetchall()}

    # --------------------------------------------------------------------------------
    # Real numbers we care about (values are expressed in *thousands* in the filing);
    # we multiply by 1,000 so they are stored here in **dollars**.
    # --------------------------------------------------------------------------------
    beginning_balances_thousands = {
        2017: 96838,
        2016: 98966,
        2015: 85207,
    }

    rows = []
    for yr, val_thousands in beginning_balances_thousands.items():
        rows.append(
            (
                year_id_map[yr],
                cat_id_map["beginning_balance"],
                val_thousands * 1000,  # convert to dollars
            )
        )

    # --------------------------------------------------------------------------------
    # Add extra, irrelevant rows for distraction purposes (random numbers)
    # --------------------------------------------------------------------------------
    for yr in all_years:
        for cat in ["expense", "ending_balance", "adjustments", "write_offs"]:
            rows.append(
                (
                    year_id_map[yr],
                    cat_id_map[cat],
                    randint(10_000, 300_000) * 1000,  # random dollars
                )
            )

    cur.executemany(
        "INSERT INTO rollforward_values(fiscal_year_id, category_id, amount_dollars) VALUES (?,?,?)",
        rows,
    )


def _seed_noise_tables(cur: sqlite3.Cursor):
    # Populate operating_segments & segment_metrics with meaningless data
    segments = ["Senior Housing", "Medical Office", "Life Science", "Out-Patient", "Canada", "U.K."]
    cur.executemany("INSERT INTO operating_segments(segment) VALUES (?)", [(s,) for s in segments])

    # Build map id->segment
    cur.execute("SELECT id, segment FROM operating_segments")
    seg_ids = [row[0] for row in cur.fetchall()]

    metrics = ["NOI", "Occupancy", "EBITDA", "FFO", "Revenue"]

    metric_rows = []
    for seg_id in seg_ids:
        for metric in metrics:
            metric_rows.append((seg_id, metric, round(random() * 1000, 2)))

    cur.executemany(
        "INSERT INTO segment_metrics(segment_id, metric, value) VALUES (?,?,?)",
        metric_rows,
    )


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_tables(cur)
    _seed_core_data(cur)
    _seed_noise_tables(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance DB with a normalized schema and distractor data.")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite file to create (default: synthetic_finance.db)")
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()