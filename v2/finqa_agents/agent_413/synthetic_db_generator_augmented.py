import argparse
import random
import sqlite3
from pathlib import Path

"""
This *augmented* database generator builds on top of the minimal schema that
was already sufficient to answer the question.  The goals of the augmented DB
are:

1. Increase the number of tables and the volume of data, so that a naive agent
   cannot simply enumerate everything.
2. Introduce distracting / look-alike rows (e.g., several companies and
   several metrics with very similar wording).
3. Preserve a clear, multi-hop path that still yields the **one correct
   answer** when the *right* combination of tools is used.

Schema (new parts marked with ➕)  
---------------------------------
companies
    company_id  INTEGER PRIMARY KEY
    name        TEXT UNIQUE

statements
    statement_id   INTEGER PRIMARY KEY
    company_id     INTEGER  (FK → companies.company_id)
    statement_type TEXT      -- e.g. "Comprehensive Income", "Income Statement"
    year           INTEGER

metrics
    metric_id   INTEGER PRIMARY KEY
    metric_name TEXT UNIQUE

statement_line_items
    id            INTEGER PRIMARY KEY
    statement_id  INTEGER  (FK → statements.statement_id)
    metric_id     INTEGER  (FK → metrics.metric_id)
    value_mm      REAL      -- value in *millions*

The *minimal* DB contained only the latter two tables (named slightly
 differently).  We keep their semantics but rename them to fit the expanded
 schema.
"""

###############################################################################
# Helpers                                                                     #
###############################################################################

def exec_script(conn: sqlite3.Connection, script: str):
    """Execute a multi-statement SQL script."""
    cur = conn.cursor()
    cur.executescript(script)
    conn.commit()
    cur.close()


def create_schema(conn: sqlite3.Connection):
    schema_sql = """
    PRAGMA foreign_keys = ON;

    CREATE TABLE IF NOT EXISTS companies (
        company_id  INTEGER PRIMARY KEY,
        name        TEXT UNIQUE NOT NULL
    );

    CREATE TABLE IF NOT EXISTS statements (
        statement_id   INTEGER PRIMARY KEY,
        company_id     INTEGER NOT NULL,
        statement_type TEXT NOT NULL,
        year           INTEGER NOT NULL,
        FOREIGN KEY(company_id) REFERENCES companies(company_id)
    );

    CREATE TABLE IF NOT EXISTS metrics (
        metric_id   INTEGER PRIMARY KEY,
        metric_name TEXT UNIQUE NOT NULL
    );

    CREATE TABLE IF NOT EXISTS statement_line_items (
        id            INTEGER PRIMARY KEY,
        statement_id  INTEGER NOT NULL,
        metric_id     INTEGER NOT NULL,
        value_mm      REAL NOT NULL,
        FOREIGN KEY(statement_id) REFERENCES statements(statement_id),
        FOREIGN KEY(metric_id)    REFERENCES metrics(metric_id)
    );
    """
    exec_script(conn, schema_sql)


def seed_companies(conn: sqlite3.Connection) -> int:
    """Insert several companies and return NBCUniversal's *company_id*."""
    companies = [
        "NBCUniversal Media, LLC",
        "Comcast Corporation",
        "Peacock Streaming, Inc.",
        "DreamWorks Animation",
        "Universal Parks & Resorts",
    ]
    cur = conn.cursor()
    for name in companies:
        cur.execute("INSERT OR IGNORE INTO companies(name) VALUES (?)", (name,))
    conn.commit()

    cur.execute("SELECT company_id FROM companies WHERE name = ?", ("NBCUniversal Media, LLC",))
    nbc_id = cur.fetchone()[0]
    cur.close()
    return nbc_id


def seed_metrics(conn: sqlite3.Connection) -> int:
    """Insert a long list of metrics.  Return *metric_id* for the target row."""

    real_metric = "Comprehensive income attributable to NBCUniversal"

    look_alikes = [
        "Comprehensive income",
        "Comprehensive income attributable to parent",
        "Comprehensive income attributable to Comcast",
        "Comprehensive loss",
        "Net income",
        "Operating cash flow",
        "Adjusted EBITDA",
    ]

    all_metrics = [real_metric] + look_alikes

    cur = conn.cursor()
    for m in all_metrics:
        cur.execute("INSERT OR IGNORE INTO metrics(metric_name) VALUES (?)", (m,))
    conn.commit()

    cur.execute("SELECT metric_id FROM metrics WHERE metric_name = ?", (real_metric,))
    metric_id = cur.fetchone()[0]
    cur.close()
    return metric_id


def seed_statements_and_lines(conn: sqlite3.Connection, nbc_id: int, target_metric_id: int):
    """Populate both target data *and* plenty of distracting data."""
    cur = conn.cursor()

    # ------------------------
    # 1) NBCUniversal (target)
    # ------------------------
    target_vals = {
        2013: 2017.0,
        2014: 2972.0,
        2015: 3361.0,
    }
    for yr, val in target_vals.items():
        cur.execute(
            "INSERT INTO statements(company_id, statement_type, year) VALUES (?,?,?)",
            (nbc_id, "Comprehensive Income", yr),
        )
        stmt_id = cur.lastrowid
        cur.execute(
            "INSERT INTO statement_line_items(statement_id, metric_id, value_mm) VALUES (?,?,?)",
            (stmt_id, target_metric_id, val),
        )

    # ----------------------------------
    # 2) Insert *distractor* information
    # ----------------------------------
    #   – Other companies with identical metric names but different values
    #   – Other metrics for the same & different companies
    companies_rows = cur.execute("SELECT company_id FROM companies WHERE company_id <> ?", (nbc_id,)).fetchall()
    all_company_ids = [row[0] for row in companies_rows]

    # Fetch all metric_ids (including the real one) so we can insert noise.
    all_metric_rows = cur.execute("SELECT metric_id FROM metrics").fetchall()
    all_metric_ids = [row[0] for row in all_metric_rows]

    for comp_id in all_company_ids:
        for yr in [2013, 2014, 2015]:
            stype = random.choice(["Comprehensive Income", "Income Statement", "Cash Flow Statement"])
            cur.execute(
                "INSERT INTO statements(company_id, statement_type, year) VALUES (?,?,?)",
                (comp_id, stype, yr),
            )
            stmt_id = cur.lastrowid
            # Insert 3–6 random line items per statement
            for _ in range(random.randint(3, 6)):
                metric_id = random.choice(all_metric_ids)
                value = random.uniform(100.0, 5000.0)
                cur.execute(
                    "INSERT INTO statement_line_items(statement_id, metric_id, value_mm) VALUES (?,?,?)",
                    (stmt_id, metric_id, value),
                )
    conn.commit()
    cur.close()


def main(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        nbc_id = seed_companies(conn)
        metric_id = seed_metrics(conn)
        seed_statements_and_lines(conn, nbc_id, metric_id)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(Path(args.output))
