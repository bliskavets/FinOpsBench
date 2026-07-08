import argparse
import os
import sqlite3
from datetime import date

"""
This *augmented* synthetic database generator builds on top of the minimal
schema used in the earlier step, but purposefully introduces a richer and
more convoluted schema so that an agent must perform additional reasoning /
joins to recover the numbers that matter.

Schema overview (SQLite):

1. fiscal_years
   id          INTEGER PRIMARY KEY AUTOINCREMENT
   year        INTEGER UNIQUE                -- e.g. 2010
   start_date  TEXT  (ISO date string)
   end_date    TEXT

2. metrics
   id          INTEGER PRIMARY KEY AUTOINCREMENT
   name        TEXT UNIQUE                  -- e.g. "effective_tax_rate"
   unit        TEXT                         -- e.g. "%", "USDm"

3. year_metrics
   year_id     INTEGER  REFERENCES fiscal_years(id)
   metric_id   INTEGER  REFERENCES metrics(id)
   value       REAL
   PRIMARY KEY (year_id, metric_id)

4. tax_rate_adjustments      -- red-herring table (not actually used)
   year_id     INTEGER REFERENCES fiscal_years(id)
   note        TEXT
   delta       REAL

Only by joining fiscal_years → year_metrics → metrics can one obtain the
three effective tax rate values that are needed for the question.  A number
of unrelated rows (additional metrics & years) are inserted to make direct
full-table scans less attractive.
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_dir(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def create_tables(cur: sqlite3.Cursor):
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL,
            start_date TEXT,
            end_date TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            unit TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS year_metrics (
            year_id INTEGER,
            metric_id INTEGER,
            value REAL,
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY (year_id)  REFERENCES fiscal_years(id),
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_rate_adjustments (
            year_id INTEGER,
            note TEXT,
            delta REAL,
            FOREIGN KEY (year_id) REFERENCES fiscal_years(id)
        );
        """
    )


def seed_static_reference_data(cur: sqlite3.Cursor):
    """Insert metric names and fiscal years (past decade)."""
    # Insert metrics first so we can look up their ids later
    metric_names = [
        ("effective_tax_rate", "%"),  # the one we need
        ("corporate_statutory_rate", "%"),
        ("interest_income", "USDm"),
        ("net_sales_growth", "%"),
        ("rnd_expense", "USDm"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO metrics (name, unit) VALUES (?, ?);",
        metric_names,
    )

    # Insert fiscal years: 2006-2012 inclusive
    years = list(range(2006, 2013))
    for yr in years:
        start = date(yr - 1, 9, 26)  # Apple-style fiscal year (approx.)
        end = date(yr, 9, 25)
        cur.execute(
            "INSERT OR IGNORE INTO fiscal_years (year, start_date, end_date) VALUES (?, ?, ?);",
            (yr, start.isoformat(), end.isoformat()),
        )


def populate_year_metrics(cur: sqlite3.Cursor):
    """Fill 'year_metrics' with both relevant and distracting data."""
    # Helper to fetch ids
    cur.execute("SELECT id, name FROM metrics;")
    metric_id_map = {name: mid for (mid, name) in cur.fetchall()}

    cur.execute("SELECT id, year FROM fiscal_years;")
    year_id_map = {year: yid for (yid, year) in cur.fetchall()}

    # Effective tax rate values – ***ground truth***
    eff_tax_rates = {
        2010: 24.0,
        2009: 32.0,
        2008: 32.0,
        # extra years (noise)
        2011: 28.0,
        2012: 30.0,
    }

    rows = []
    for yr, rate in eff_tax_rates.items():
        rows.append((year_id_map[yr], metric_id_map["effective_tax_rate"], rate))

    # Add some noisy metrics for every year
    import random
    random.seed(42)
    for yr in year_id_map:
        # Interest income (USD millions)
        ii_val = random.uniform(100, 800)
        rows.append((year_id_map[yr], metric_id_map["interest_income"], round(ii_val, 2)))

        # Net sales growth %
        growth = random.uniform(-10, 60)
        rows.append((year_id_map[yr], metric_id_map["net_sales_growth"], round(growth, 1)))

    # Insert all at once
    cur.executemany(
        "INSERT OR REPLACE INTO year_metrics (year_id, metric_id, value) VALUES (?, ?, ?);",
        rows,
    )

    # Populate adjustment table with irrelevant deltas (all zero for now)
    for yr, yid in year_id_map.items():
        cur.execute(
            "INSERT OR IGNORE INTO tax_rate_adjustments (year_id, note, delta) VALUES (?, ?, ?);",
            (yid, "No adjustment recorded", 0.0),
        )


def generate_augmented_db(path: str):
    make_dir(path)
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    create_tables(cur)
    seed_static_reference_data(cur)
    populate_year_metrics(cur)

    conn.commit()
    conn.close()
    print(f"[Augmented] synthetic database created at {path}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database.",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)


if __name__ == "__main__":
    main()
