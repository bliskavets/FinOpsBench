import argparse
import os
import random
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create the richer / augmented schema for the synthetic finance DB."""

    # A catalogue of companies.  (In a realistic setting we could store many more.)
    cur.execute(
        """
        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY,
            name         TEXT UNIQUE
        );
        """
    )

    # Individual consolidated statements – we split metadata (which statement, which
    # year) from the granular metric/basis/value entries to increase indirection.
    cur.execute(
        """
        CREATE TABLE statements (
            statement_id INTEGER PRIMARY KEY,
            company_id   INTEGER,
            year         INTEGER,
            statement_type TEXT,          -- e.g., 'balance sheet', 'income statement'
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );
        """
    )

    # Every numeric datapoint lives here; composite primary key enforces uniqueness.
    cur.execute(
        """
        CREATE TABLE statement_metrics (
            statement_id INTEGER,
            metric       TEXT,            -- e.g., 'assets', 'liabilities'
            basis        TEXT,            -- 'reported' vs 'pro_forma'
            value        REAL,            -- stored in billions USD
            PRIMARY KEY(statement_id, metric, basis),
            FOREIGN KEY(statement_id) REFERENCES statements(statement_id)
        );
        """
    )

    # Optional – alias table to map synonyms to canonical metric names.
    cur.execute(
        """
        CREATE TABLE metric_alias (
            alias   TEXT PRIMARY KEY,
            metric  TEXT
        );
        """
    )


# ---------------------------------------------------------------------------
# Deterministic synthetic data population
# ---------------------------------------------------------------------------

def _insert_companies(cur: sqlite3.Cursor):
    companies = [
        (1, "JPMorgan Chase & Co."),
        (2, "Bank of Springfield"),
        (3, "Acme Finance Holdings"),
    ]
    cur.executemany("INSERT INTO companies (company_id, name) VALUES (?, ?);", companies)


def _insert_statements_and_metrics(cur: sqlite3.Cursor):
    """Populate a handful of statements and their metrics.

    Only one of them actually contains the numbers required by the downstream task
    (JPMorgan 2007 pro-forma Assets & Liabilities).  Numerous decoy entries are added
    so that an agent must select the correct company / year / basis instead of simply
    reading the first matching row.
    """

    rng = random.Random(42)  # guarantee reproducibility

    # Helper to write one balance-sheet metric for a specific statement.
    def add_metric(st_id: int, metric: str, reported: float, pro_forma: float):
        cur.executemany(
            "INSERT INTO statement_metrics (statement_id, metric, basis, value) VALUES (?, ?, ?, ?);",
            [
                (st_id, metric, "reported", reported),
                (st_id, metric, "pro_forma", pro_forma),
            ],
        )

    statement_id = 1

    # ------------------------------------------------
    # JPMorgan Chase balance sheets for 2006 and 2007.
    # ------------------------------------------------
    cur.execute(
        "INSERT INTO statements (statement_id, company_id, year, statement_type) VALUES (?, ?, ?, ?);",
        (statement_id, 1, 2006, "balance sheet"),
    )
    add_metric(statement_id, "assets", 1367.2, 1410.5)
    add_metric(statement_id, "liabilities", 1250.4, 1298.6)
    statement_id += 1

    cur.execute(
        "INSERT INTO statements (statement_id, company_id, year, statement_type) VALUES (?, ?, ?, ?);",
        (statement_id, 1, 2007, "balance sheet"),
    )
    # The critical numbers that the agent ultimately needs.
    add_metric(statement_id, "assets", 1562.1, 1623.9)
    add_metric(statement_id, "liabilities", 1438.9, 1500.9)
    add_metric(statement_id, "net_income", 15.4, 15.2)
    statement_id += 1

    # ---------------------------------------------------
    # A variety of DEC0Y statements for other companies.
    # ---------------------------------------------------
    for comp_id in (2, 3):
        for yr in (2006, 2007, 2008):
            cur.execute(
                "INSERT INTO statements (statement_id, company_id, year, statement_type) VALUES (?, ?, ?, ?);",
                (statement_id, comp_id, yr, "balance sheet"),
            )
            # generate semi-plausible random values
            assets_rept = rng.uniform(200, 800)
            assets_pf = assets_rept * rng.uniform(1.01, 1.20)
            liabilities_rept = assets_rept * rng.uniform(0.80, 0.95)
            liabilities_pf = liabilities_rept * rng.uniform(1.01, 1.20)

            add_metric(statement_id, "assets", round(assets_rept, 1), round(assets_pf, 1))
            add_metric(statement_id, "liabilities", round(liabilities_rept, 1), round(liabilities_pf, 1))
            statement_id += 1

    # --------------------------------------------------------------
    # Populate the alias table with a handful of synonyms & typos.
    # --------------------------------------------------------------
    aliases = [
        ("total assets", "assets"),
        ("tot_assets", "assets"),
        ("total liabilities", "liabilities"),
        ("shareholder equity", "equity"),  # note: equity is *not* populated
    ]
    cur.executemany("INSERT INTO metric_alias (alias, metric) VALUES (?, ?);", aliases)


# ---------------------------------------------------------------------------
# Public entry-point
# ---------------------------------------------------------------------------

def create_db(db_path: str = DEFAULT_DB_PATH):
    # Always start fresh so that repeated invocations are deterministic.
    target = Path(db_path)
    if target.exists():
        target.unlink()

    conn = sqlite3.connect(target)
    cur = conn.cursor()

    # 1. Create tables.
    _create_schema(cur)

    # 2. Insert data.
    _insert_companies(cur)
    _insert_statements_and_metrics(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI wrapper so the script can be executed directly.
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)
    print(f"Synthetic finance DB successfully written to '{args.output}'.")


if __name__ == "__main__":
    main()
