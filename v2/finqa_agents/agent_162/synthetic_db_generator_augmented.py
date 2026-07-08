import argparse
import sqlite3
from typing import List, Tuple

"""
This generator builds a **richer / noisier** SQLite schema than the minimal
one created in `synthetic_db_generator.py` so that tool-using agents need to
navigate a more complex structure.

Schema overview (only the subset necessary for the answer will be queried by
higher-level abstractions, yet many decoy tables / rows are present):

1. reports
   id INTEGER PK
   company TEXT
   filing_type TEXT  -- e.g. "10-K"
   fiscal_year INTEGER

2. fiscal_years
   id INTEGER PK
   year INTEGER
   report_id INTEGER  FK → reports(id)

3. risk_categories
   id INTEGER PK
   name TEXT UNIQUE  -- e.g. "interest rates"

4. var_metrics
   id INTEGER PK
   metric_name TEXT UNIQUE  -- e.g. "avg_daily_var"
   description TEXT

5. var_values
   id INTEGER PK
   category_id INTEGER  FK → risk_categories(id)
   year_id INTEGER      FK → fiscal_years(id)
   metric_id INTEGER    FK → var_metrics(id)
   value_million REAL   -- stored in $ millions

6. exposures          -- COMPLETELY IRRELEVANT to the current question.
   id INTEGER PK
   category_id INTEGER FK → risk_categories(id)
   year_id INTEGER     FK → fiscal_years(id)
   avg_exposure REAL

Only rows in `var_values` with metric_id corresponding to "avg_daily_var"
are useful for solving the task. All other rows exist to increase search
space complexity.
"""

# ---------------------------------------------------------------------------
# Core (correct) data points – these are needed to answer the question.
# They replicate the values inside the markdown table from the scenario.
# ---------------------------------------------------------------------------
CORRECT_VAR_DATA: List[Tuple[str, int, float]] = [
    ("interest rates", 2017, 40.0),
    ("interest rates", 2016, 45.0),
    ("interest rates", 2015, 47.0),

    ("equity prices", 2017, 24.0),
    ("equity prices", 2016, 25.0),
    ("equity prices", 2015, 26.0),

    ("currency rates", 2017, 12.0),
    ("currency rates", 2016, 21.0),
    ("currency rates", 2015, 30.0),

    ("commodity prices", 2017, 13.0),
    ("commodity prices", 2016, 17.0),
    ("commodity prices", 2015, 20.0),

    ("diversification effect", 2017, -35.0),
    ("diversification effect", 2016, -45.0),
    ("diversification effect", 2015, -47.0),

    ("total", 2017, 54.0),
    ("total", 2016, 63.0),
    ("total", 2015, 76.0),
]

# ---------------------------------------------------------------------------
# Decoy / noise data points – NOT relevant for the answer but present so that
# agents must focus on the correct metric and category.
# ---------------------------------------------------------------------------

# Extra categories that never appear in the scenario but add clutter
EXTRA_CATEGORIES = [
    "credit spreads",
    "inflation linked",
    "mortgage rates",
]

# Random synthetic yearly values for those categories (arbitrary numbers)
EXTRA_VAR_DATA: List[Tuple[str, int, float]] = []
for cat in EXTRA_CATEGORIES:
    for yr in (2015, 2016, 2017):
        EXTRA_VAR_DATA.append((cat, yr, 10.0 + hash(f"{cat}{yr}") % 30))

# Some additional metrics for every category-year combination (decoy metrics)
DEC0Y_METRICS = {
    "high_var": lambda base: base * 1.8,
    "low_var": lambda base: base * 0.5,
    "expected_shortfall": lambda base: base * 2.2,
}

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def drop_tables(cur: sqlite3.Cursor):
    cur.executescript(
        """
        DROP TABLE IF EXISTS exposures;
        DROP TABLE IF EXISTS var_values;
        DROP TABLE IF EXISTS var_metrics;
        DROP TABLE IF EXISTS risk_categories;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS reports;
        """
    )


def create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        CREATE TABLE reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            filing_type TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL
        );

        CREATE TABLE fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            report_id INTEGER NOT NULL,
            FOREIGN KEY (report_id) REFERENCES reports(id)
        );

        CREATE TABLE risk_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE var_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT NOT NULL UNIQUE,
            description TEXT
        );

        CREATE TABLE var_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value_million REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES risk_categories(id),
            FOREIGN KEY (year_id) REFERENCES fiscal_years(id),
            FOREIGN KEY (metric_id) REFERENCES var_metrics(id)
        );

        CREATE TABLE exposures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            avg_exposure REAL NOT NULL,
            FOREIGN KEY (category_id) REFERENCES risk_categories(id),
            FOREIGN KEY (year_id) REFERENCES fiscal_years(id)
        );
        """
    )


def populate_reference_tables(cur: sqlite3.Cursor):
    # 1) Insert a single report for GS 2017 10-K (arbitrary choice)
    cur.execute(
        "INSERT INTO reports (company, filing_type, fiscal_year) VALUES (?,?,?)",
        ("The Goldman Sachs Group, Inc.", "10-K", 2017),
    )
    report_id = cur.lastrowid

    # 2) Fiscal years 2015-2017 tied to that report
    year_to_id = {}
    for yr in (2015, 2016, 2017):
        cur.execute(
            "INSERT INTO fiscal_years (year, report_id) VALUES (?, ?)",
            (yr, report_id),
        )
        year_to_id[yr] = cur.lastrowid

    # 3) Risk categories (correct + extra)
    all_categories = {row[0] for row in CORRECT_VAR_DATA}.union(EXTRA_CATEGORIES)
    category_to_id = {}
    for cat in sorted(all_categories):
        cur.execute("INSERT INTO risk_categories (name) VALUES (?)", (cat,))
        category_to_id[cat] = cur.lastrowid

    # 4) var_metrics entries – include the real one plus decoys
    metric_to_id = {}
    metric_defs = [("avg_daily_var", "Average daily Value-at-Risk in $ millions")]
    metric_defs.extend((m, f"Synthetic decoy metric {m}") for m in DEC0Y_METRICS.keys())
    for metric_name, descr in metric_defs:
        cur.execute(
            "INSERT INTO var_metrics (metric_name, description) VALUES (?, ?)",
            (metric_name, descr),
        )
        metric_to_id[metric_name] = cur.lastrowid

    return category_to_id, year_to_id, metric_to_id


def insert_var_values(cur: sqlite3.Cursor, category_to_id, year_to_id, metric_to_id):
    # Insert the CORRECT avg_daily_var rows
    for cat, yr, val in CORRECT_VAR_DATA:
        cur.execute(
            "INSERT INTO var_values (category_id, year_id, metric_id, value_million) "
            "VALUES (?,?,?,?)",
            (
                category_to_id[cat],
                year_to_id[yr],
                metric_to_id["avg_daily_var"],
                val,
            ),
        )

    # Insert EXTRAS for avg_daily_var
    for cat, yr, val in EXTRA_VAR_DATA:
        cur.execute(
            "INSERT INTO var_values (category_id, year_id, metric_id, value_million) "
            "VALUES (?,?,?,?)",
            (
                category_to_id[cat],
                year_to_id[yr],
                metric_to_id["avg_daily_var"],
                val,
            ),
        )

    # Insert decoy metrics for EVERY category-year (both correct + extra)
    for cat in category_to_id:
        for yr in year_to_id:
            # Need base value to compute fake metric. If we have real avg_daily_var
            # we'll use it; otherwise use 0 (and decoy calc will still yield something)
            cur.execute(
                "SELECT value_million FROM var_values "
                "WHERE category_id = ? AND year_id = ? AND metric_id = ?",
                (
                    category_to_id[cat],
                    year_to_id[yr],
                    metric_to_id["avg_daily_var"],
                ),
            )
            fetched = cur.fetchone()
            base = fetched[0] if fetched else 10.0  # arbitrary default
            for m_name, fn in DEC0Y_METRICS.items():
                cur.execute(
                    "INSERT INTO var_values (category_id, year_id, metric_id, value_million) "
                    "VALUES (?,?,?,?)",
                    (
                        category_to_id[cat],
                        year_to_id[yr],
                        metric_to_id[m_name],
                        fn(base),
                    ),
                )

    # Insert exposures (completely unused)
    for cat in category_to_id:
        for yr in year_to_id:
            cur.execute(
                "INSERT INTO exposures (category_id, year_id, avg_exposure) VALUES (?,?,?)",
                (
                    category_to_id[cat],
                    year_to_id[yr],
                    100 + hash(f"{cat}{yr}") % 200,
                ),
            )


def create_augmented_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    drop_tables(cur)
    create_schema(cur)
    category_to_id, year_to_id, metric_to_id = populate_reference_tables(cur)
    insert_var_values(cur, category_to_id, year_to_id, metric_to_id)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point for CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (hard mode).")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Where to write the SQLite database file.",
    )
    args = parser.parse_args()
    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
