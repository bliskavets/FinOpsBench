import argparse
import pathlib
import random
import sqlite3

"""
Augmented Synthetic Database Generator
--------------------------------------
This version builds a *richer* schema than the minimal one.  It purposely
adds extra tables, years and categories so that an agent must follow a longer
path (via the accompanying tools_augmented.py helpers) to arrive at the
correct numeric values for fiscal-year 2017 contractual obligations.

Schema
------
1. categories
       category_id INTEGER PRIMARY KEY AUTOINCREMENT
       name        TEXT UNIQUE                      -- e.g. 'long-term debt (including interest)'

2. metrics
       metric_id   INTEGER PRIMARY KEY AUTOINCREMENT
       name        TEXT UNIQUE                      -- 'total', 'lt_1_year', '1_3_years', etc.
       display_order INTEGER                        -- useful for presentation only

3. fiscal_years
       fiscal_year INTEGER PRIMARY KEY              -- 2016, 2017, 2018, ...

4. obligations
       category_id   INTEGER  REFERENCES categories(category_id)
       metric_id     INTEGER  REFERENCES metrics(metric_id)
       fiscal_year   INTEGER  REFERENCES fiscal_years(fiscal_year)
       amount_mil    REAL
       PRIMARY KEY (category_id, metric_id, fiscal_year)

Only the 2017 data are *guaranteed* to be accurate according to the scenario
text.  We also insert random/irrelevant data for 2016 to create distraction.
"""


# ---------------------------------------------------------------------------
# Reference numbers from the scenario (in millions of USD)
# ---------------------------------------------------------------------------
VALUES_2017 = {
    "long-term debt (including interest)": {
        "total": 5342.0,
        "lt_1_year": 428.0,
        "1_3_years": 1434.0,
        "3_5_years": 966.0,
        "gt_5_years": 2514.0,
    },
    "operating leases": {
        "total": 536.0,
        "lt_1_year": 171.0,
        "1_3_years": 206.0,
        "3_5_years": 80.0,
        "gt_5_years": 79.0,
    },
    "purchase obligations": {
        "total": 746.0,
        "lt_1_year": 655.0,
        "1_3_years": 71.0,
        "3_5_years": 14.0,
        "gt_5_years": 6.0,
    },
}

# Pre-compute grand totals for convenience (to be stored as its own category)
TOTALS_2017 = {
    metric: sum(cat_vals[metric] for cat_vals in VALUES_2017.values())
    for metric in [
        "total",
        "lt_1_year",
        "1_3_years",
        "3_5_years",
        "gt_5_years",
    ]
}


# ---------------------------------------------------------------------------
# Helper / builder functions
# ---------------------------------------------------------------------------

def initialise_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        DROP TABLE IF EXISTS obligations;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS categories;

        CREATE TABLE categories (
            category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT UNIQUE
        );

        CREATE TABLE metrics (
            metric_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name           TEXT UNIQUE,
            display_order  INTEGER
        );

        CREATE TABLE fiscal_years (
            fiscal_year INTEGER PRIMARY KEY
        );

        CREATE TABLE obligations (
            category_id  INTEGER,
            metric_id    INTEGER,
            fiscal_year  INTEGER,
            amount_mil   REAL,
            PRIMARY KEY (category_id, metric_id, fiscal_year),
            FOREIGN KEY (category_id) REFERENCES categories(category_id),
            FOREIGN KEY (metric_id)   REFERENCES metrics(metric_id),
            FOREIGN KEY (fiscal_year) REFERENCES fiscal_years(fiscal_year)
        );
        """
    )


def populate_reference_tables(cur: sqlite3.Cursor) -> None:
    # Categories (include legitimate + a few decoys)
    all_category_names = list(VALUES_2017.keys()) + [
        "other contractual items",  # decoy
        "outsourcing commitments",  # decoy
        "total",  # special roll-up line
    ]
    cur.executemany(
        "INSERT INTO categories(name) VALUES (?)",
        [(name,) for name in all_category_names],
    )

    # Metrics in a logical order
    metric_rows = [
        ("total", 1),
        ("lt_1_year", 2),
        ("1_3_years", 3),
        ("3_5_years", 4),
        ("gt_5_years", 5),
    ]
    cur.executemany("INSERT INTO metrics(name, display_order) VALUES (?, ?)", metric_rows)

    # Fiscal years (2016 and 2017)
    cur.executemany("INSERT INTO fiscal_years(fiscal_year) VALUES (?)", [(2016,), (2017,)])


def _category_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT category_id FROM categories WHERE name = ?", (name,))
    return cur.fetchone()[0]


def _metric_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT metric_id FROM metrics WHERE name = ?", (name,))
    return cur.fetchone()[0]


def populate_obligations(cur: sqlite3.Cursor) -> None:
    # Insert 2017 accurate data
    for cat_name, metric_dict in VALUES_2017.items():
        cat_id = _category_id(cur, cat_name)
        for metric_name, amount in metric_dict.items():
            m_id = _metric_id(cur, metric_name)
            cur.execute(
                "INSERT INTO obligations(category_id, metric_id, fiscal_year, amount_mil) "
                "VALUES (?, ?, 2017, ?)",
                (cat_id, m_id, amount),
            )

    # Insert totals for 2017 under special category "total"
    cat_total_id = _category_id(cur, "total")
    for metric_name, amount in TOTALS_2017.items():
        m_id = _metric_id(cur, metric_name)
        cur.execute(
            "INSERT INTO obligations(category_id, metric_id, fiscal_year, amount_mil) "
            "VALUES (?, ?, 2017, ?)",
            (cat_total_id, m_id, amount),
        )

    # Insert 2016 *random / irrelevant* figures to make the DB noisy
    random.seed(6)  # deterministic randomness
    for cat_name in [
        "long-term debt (including interest)",
        "operating leases",
        "purchase obligations",
        "other contractual items",
        "outsourcing commitments",
        "total",
    ]:
        cat_id = _category_id(cur, cat_name)
        for metric_name in ["total", "lt_1_year", "1_3_years", "3_5_years", "gt_5_years"]:
            m_id = _metric_id(cur, metric_name)
            # fabricate a plausible but irrelevant number
            amount = random.uniform(400.0, 8000.0)
            cur.execute(
                "INSERT INTO obligations(category_id, metric_id, fiscal_year, amount_mil) "
                "VALUES (?, ?, 2016, ?)",
                (cat_id, m_id, round(amount, 2)),
            )


# ---------------------------------------------------------------------------
# Public API – main()
# ---------------------------------------------------------------------------

def build_database(db_path: pathlib.Path) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    initialise_schema(cur)
    populate_reference_tables(cur)
    populate_obligations(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="SQLite DB file path.",
    )
    args = parser.parse_args()
    db_path = pathlib.Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)
    print(f"Augmented synthetic database created at: {db_path}")


if __name__ == "__main__":
    main()
