import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a more elaborate SQLite database that models a tiny slice of
multi-company financial history.  The schema is intentionally more
normalized (and noisy) than the minimal version used in step 2 so that agents
have to navigate a slightly more complicated environment.

Schema overview
===============
companies(id, name)
metrics(id, name, category)
financials(company_id, metric_id, year, value)

Only a subset of rows are actually relevant to the question about
International Paper’s “industry segment operating profits” for 2004 and 2005,
but many irrelevant rows are also inserted to increase the search space.
"""

DEFAULT_DB_NAME = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor):
    """Create all tables, dropping existing ones if they exist."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS financials;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS companies;

        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL UNIQUE
        );

        CREATE TABLE metrics (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT NOT NULL,
            category TEXT
        );

        CREATE TABLE financials (
            company_id INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            value      REAL NOT NULL,
            PRIMARY KEY (company_id, metric_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(id)
        );
        """
    )


def _insert_dimension_rows(cur: sqlite3.Cursor):
    """Populate dimension tables (companies & metrics) and return lookup dicts."""
    companies = [
        "International Paper",
        "Random Corp",
        "Example Industries",
        "Globex Corporation",
    ]
    metrics = [
        ("industry segment operating profits", "profitability"),
        ("net sales", "top_line"),
        ("gross profit", "profitability"),
        ("operating income", "profitability"),
        ("EBITDA", "profitability"),
        ("total assets", "balance_sheet"),
    ]

    cur.executemany("INSERT INTO companies(name) VALUES (?)", [(c,) for c in companies])
    cur.executemany("INSERT INTO metrics(name, category) VALUES (?, ?)", metrics)

    # Build fast lookup dictionaries {name: id}
    cur.execute("SELECT id, name FROM companies")
    company_lookup = {row[1]: row[0] for row in cur.fetchall()}
    cur.execute("SELECT id, name FROM metrics")
    metric_lookup = {row[1]: row[0] for row in cur.fetchall()}
    return company_lookup, metric_lookup


def _populate_financials(cur: sqlite3.Cursor, company_id: int, metric_id: int, years, values):
    """Insert a series of (company, metric, year, value) rows."""
    rows = [(company_id, metric_id, year, val) for year, val in zip(years, values)]
    cur.executemany(
        "INSERT INTO financials(company_id, metric_id, year, value) VALUES (?,?,?,?)",
        rows,
    )


def _generate_noise_values(n, base=1000, spread=500):
    """Return *n* pseudo-random float values around a base amount."""
    return [round(random.uniform(base - spread, base + spread), 2) for _ in range(n)]


# ---------------------------------------------------------------------------
# Main database builder
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    random.seed(42)  # deterministic noise

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Schema
    _create_schema(cur)

    # 2. Dimension rows
    company_id, metric_id = _insert_dimension_rows(cur)

    # 3. Facts (financials)
    years = [2003, 2004, 2005, 2006]

    # ---- Relevant rows for the task --------------------------------------
    intl_paper_id = company_id["International Paper"]
    op_metric_id = metric_id["industry segment operating profits"]
    ip_values = {
        2003: 1650.0,  # arbitrary
        2004: 1703.0,  # GIVEN in scenario
        2005: 1622.0,  # GIVEN in scenario
        2006: 2074.0,  # GIVEN in scenario (not strictly necessary but nice to have)
    }
    _populate_financials(
        cur,
        intl_paper_id,
        op_metric_id,
        years,
        [ip_values[y] for y in years],
    )

    # ---- Add plenty of distracting noise ---------------------------------
    other_companies = [cid for name, cid in company_id.items() if name != "International Paper"]
    other_metrics = [mid for name, mid in metric_id.items() if name != "industry segment operating profits"]

    for c_id in other_companies:
        for m_id in metric_id.values():
            _populate_financials(cur, c_id, m_id, years, _generate_noise_values(len(years)))

    # Additionally, add many irrelevant metrics for International Paper.
    for m_id in other_metrics:
        _populate_financials(cur, intl_paper_id, m_id, years, _generate_noise_values(len(years)))

    conn.commit()
    conn.close()

    print(f"[augmented-db] Created database at {db_path.resolve()}")


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite finance DB."
    )
    parser.add_argument(
        "--output",
        type=str,
        default=DEFAULT_DB_NAME,
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()
    db_path = Path(args.output)

    # Ensure parent directory exists
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)


if __name__ == "__main__":
    main()
