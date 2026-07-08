import argparse
import sqlite3
import random

"""
Augmented synthetic database generator for the financial scenario.
Compared with the minimal version, this generator deliberately
introduces a richer schema, several additional entities and a large
amount of irrelevant (distracting) data to make the environment more
challenging for autonomous agents.

Schema overview (star-schema-like):

    companies (company_id PK, name)
    metrics   (metric_id  PK, name)
    years     (year_id    PK, calendar_year INTEGER)

    financial_data (
        company_id  FK → companies,
        metric_id   FK → metrics,
        year_id     FK → years,
        amount      REAL,
        PRIMARY KEY (company_id, metric_id, year_id)
    )

Only a tiny fraction of the rows are actually required to answer the
target question (pre-tax earnings for Goldman Sachs in 2010 & 2011);
the rest exist to increase search-space size.
"""

###############################################################################
# Helper functions
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id INTEGER PRIMARY KEY,
            name       TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metrics (
            metric_id  INTEGER PRIMARY KEY,
            name       TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS years (
            year_id        INTEGER PRIMARY KEY,
            calendar_year  INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS financial_data (
            company_id INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            year_id    INTEGER NOT NULL,
            amount     REAL    NOT NULL,
            PRIMARY KEY (company_id, metric_id, year_id),
            FOREIGN KEY (company_id) REFERENCES companies(company_id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(metric_id),
            FOREIGN KEY (year_id)    REFERENCES years(year_id)
        );
        """
    )
    conn.commit()


def populate_reference_entities(conn: sqlite3.Connection) -> None:
    """Insert the static dimension tables: companies, metrics, years."""
    cur = conn.cursor()

    companies = [
        (1, "Goldman Sachs"),
        (2, "ACME Financial"),
        (3, "Random Bank Corp"),
    ]
    cur.executemany("INSERT OR IGNORE INTO companies(company_id, name) VALUES(?, ?);", companies)

    metrics = [
        (1, "pre_tax_earnings"),
        (2, "operating_expenses"),
        (3, "total_net_revenues"),
        (4, "commissions_and_fees"),
        (5, "equities_client_execution"),
    ]
    cur.executemany("INSERT OR IGNORE INTO metrics(metric_id, name) VALUES(?, ?);", metrics)

    years = [(i, yr) for i, yr in enumerate(range(2008, 2014), start=1)]  # 2008-2013 inclusive
    cur.executemany("INSERT OR IGNORE INTO years(year_id, calendar_year) VALUES(?, ?);", years)

    conn.commit()


def _year_id(cur: sqlite3.Cursor, calendar_year: int) -> int:
    cur.execute("SELECT year_id FROM years WHERE calendar_year = ?;", (calendar_year,))
    return cur.fetchone()[0]


def populate_measurements(conn: sqlite3.Connection) -> None:
    """Insert both the required and a large set of irrelevant rows."""
    cur = conn.cursor()

    # Mapping helpers
    cur.execute("SELECT company_id, name FROM companies;")
    company_map = {name: cid for cid, name in cur.fetchall()}

    cur.execute("SELECT metric_id, name FROM metrics;")
    metric_map = {name: mid for mid, name in cur.fetchall()}

    # Required factual rows for the task (Goldman Sachs pre-tax earnings)
    essential_rows = [
        (company_map["Goldman Sachs"], metric_map["pre_tax_earnings"], _year_id(cur, 2010), 6802.0),
        (company_map["Goldman Sachs"], metric_map["pre_tax_earnings"], _year_id(cur, 2011), 4443.0),
        (company_map["Goldman Sachs"], metric_map["pre_tax_earnings"], _year_id(cur, 2012), 5644.0),
    ]

    # Generate a large number of distractor rows: other metrics, years, & companies.
    distractor_rows = []
    rnd = random.Random(42)
    for comp_id in company_map.values():
        for met_id in metric_map.values():
            for yr in range(2008, 2014):
                # Skip the already-inserted essential GS rows for pre-tax earnings
                if (
                    comp_id == company_map["Goldman Sachs"] and
                    met_id == metric_map["pre_tax_earnings"] and
                    yr in (2010, 2011, 2012)
                ):
                    continue
                amount = rnd.uniform(1000.0, 20000.0)
                distractor_rows.append((comp_id, met_id, _year_id(cur, yr), round(amount, 2)))

    all_rows = essential_rows + distractor_rows

    cur.executemany(
        """
        INSERT OR REPLACE INTO financial_data(company_id, metric_id, year_id, amount)
        VALUES(?, ?, ?, ?);
        """,
        all_rows,
    )
    conn.commit()

###############################################################################
# Entrypoint
###############################################################################

def main(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_reference_entities(conn)
        populate_measurements(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database for the task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite file will be written.")
    args = parser.parse_args()
    main(args.output)
