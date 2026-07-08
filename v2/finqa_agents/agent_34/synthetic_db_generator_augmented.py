import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* synthetic SQLite database that contains both the data
needed to answer the target question and a significant amount of
irrelevant (distractor) data meant to increase reasoning complexity for
agents.

Schema (augmented version)
============================================================
companies
    id            INTEGER PRIMARY KEY
    name          TEXT UNIQUE NOT NULL
    ticker        TEXT UNIQUE
    sector        TEXT

company_aliases
    company_id    INTEGER REFERENCES companies(id)
    alias         TEXT,
    PRIMARY KEY (company_id, alias)

performance_metrics
    company_id    INTEGER        -- FK to companies.id
    year          INTEGER
    metric_type   TEXT            -- e.g. "stock_index", "revenue", ...
    value         REAL
    PRIMARY KEY (company_id, year, metric_type)

metric_definitions   -- purely distractor / flavour table
    metric_type   TEXT PRIMARY KEY
    description   TEXT
============================================================

Only two rows inside `performance_metrics` (2014 + 2015) for
"The Priceline Group Inc." are *strictly* needed for the question, but
we additionally populate:
  * Historical data for 2010-2013 for the same company.
  * Several other companies (with random values) to act as noise.
  * Extra metric types such as "revenue" and "employees" as further noise.

The final answer remains attainable, but an agent will need to:
1. Identify the correct company ID from the name (possibly via alias).
2. Query the correct metric_type ("stock_index").
3. Calculate growth between 2014 and 2015.
"""

# ---------------------------------------------------------------------------
# Core reference data for the target company (truthful values)
# ---------------------------------------------------------------------------
PRICELINE_STOCK_VALUES: List[Tuple[int, float]] = [
    (2010, 100.00),
    (2011, 117.06),
    (2012, 155.27),
    (2013, 290.93),
    (2014, 285.37),
    (2015, 319.10),
]

# ---------------------------------------------------------------------------
# Helper / utility functions
# ---------------------------------------------------------------------------

def _rand_float(low: float = 50.0, high: float = 400.0) -> float:
    """Return a random float with 2-decimal precision for distractor data."""
    return round(random.uniform(low, high), 2)


def insert_many(cursor, sql: str, rows: List[Tuple]):
    if rows:
        cursor.executemany(sql, rows)

# ---------------------------------------------------------------------------
# Main DB creation logic
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Remove an existing DB to make the script idempotent
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Create tables
        cur.executescript(
            """
            CREATE TABLE companies (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                name    TEXT UNIQUE NOT NULL,
                ticker  TEXT UNIQUE,
                sector  TEXT
            );

            CREATE TABLE company_aliases (
                company_id  INTEGER NOT NULL,
                alias       TEXT NOT NULL,
                PRIMARY KEY (company_id, alias),
                FOREIGN KEY (company_id) REFERENCES companies(id)
            );

            CREATE TABLE performance_metrics (
                company_id   INTEGER NOT NULL,
                year         INTEGER NOT NULL,
                metric_type  TEXT NOT NULL,
                value        REAL NOT NULL,
                PRIMARY KEY (company_id, year, metric_type),
                FOREIGN KEY (company_id) REFERENCES companies(id)
            );

            CREATE TABLE metric_definitions (
                metric_type TEXT PRIMARY KEY,
                description TEXT
            );
            """
        )

        # Insert metric definitions (some are distractors)
        metric_defs = [
            ("stock_index", "Synthetic closing price scaled to 2010 base 100."),
            ("revenue", "Total revenue in millions of USD."),
            ("employees", "Number of full-time equivalent employees."),
        ]
        insert_many(cur, "INSERT INTO metric_definitions VALUES (?, ?)", metric_defs)

        # Insert companies (target + distractors)
        companies = [
            ("The Priceline Group Inc.", "PCLN", "Online Travel"),
            ("Alpha Corp", "ALPC", "Technology"),
            ("Beta Industries", "BETI", "Manufacturing"),
            ("Gamma Entertainment", "GENT", "Media"),
            ("Delta Health", "DLTH", "Healthcare"),
        ]
        insert_many(cur, "INSERT INTO companies (name, ticker, sector) VALUES (?, ?, ?)", companies)

        # Retrieve generated IDs
        cur.execute("SELECT id, name FROM companies")
        id_lookup = {name: cid for cid, name in cur.fetchall()}
        priceline_id = id_lookup["The Priceline Group Inc."]

        # Insert an alias for the target company to add indirection
        cur.execute(
            "INSERT INTO company_aliases (company_id, alias) VALUES (?, ?)",
            (priceline_id, "Priceline")
        )

        # ------------------------------------------------------------------
        # 1. Insert TRUE stock_index metric rows for Priceline
        # ------------------------------------------------------------------
        stock_rows = [
            (priceline_id, year, "stock_index", value) for year, value in PRICELINE_STOCK_VALUES
        ]
        insert_many(
            cur,
            "INSERT INTO performance_metrics (company_id, year, metric_type, value) VALUES (?, ?, ?, ?)",
            stock_rows,
        )

        # 2. Insert distractor metric rows for Priceline (different metric types)
        distractor_metrics = []
        for year in range(2010, 2016):
            distractor_metrics.append((priceline_id, year, "revenue", _rand_float(500, 3000)))
            distractor_metrics.append((priceline_id, year, "employees", random.randint(1000, 10000)))
        insert_many(cur, "INSERT INTO performance_metrics VALUES (?, ?, ?, ?)", distractor_metrics)

        # 3. Insert stock_index metrics for OTHER companies (distractors)
        other_metric_rows = []
        for name in ("Alpha Corp", "Beta Industries", "Gamma Entertainment", "Delta Health"):
            cid = id_lookup[name]
            for year in range(2010, 2016):
                other_metric_rows.append((cid, year, "stock_index", _rand_float()))
                # plus some other metric types to make the dataset richer
                other_metric_rows.append((cid, year, "revenue", _rand_float(100, 10000)))
                other_metric_rows.append((cid, year, "employees", random.randint(200, 15000)))
        insert_many(cur, "INSERT INTO performance_metrics VALUES (?, ?, ?, ?)", other_metric_rows)

        conn.commit()

        # Create a few indices to speed things up (not strictly necessary but realistic)
        cur.executescript(
            """
            CREATE INDEX idx_perf_company_year ON performance_metrics(company_id, year);
            CREATE INDEX idx_alias_text ON company_aliases(alias);
            """
        )

    print(f"Augmented synthetic DB created at {db_path.resolve()}")

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten.",
    )
    args = parser.parse_args()
    create_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
