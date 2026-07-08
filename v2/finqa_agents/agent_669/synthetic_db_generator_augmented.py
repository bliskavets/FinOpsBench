import argparse
import sqlite3
from random import randint, uniform

"""
Synthetic DB Generator (Augmented Version – Step 5)
--------------------------------------------------
This script produces a **richer** SQLite database that still encodes the
facts required to answer the question (percentage change in *net revenue*
from 2016 → 2017) while introducing additional structure and distracting
information to make automated reasoning harder.

Schema Overview
===============
1.  company
        id          INTEGER PK
        name        TEXT (unique)

2.  financial_metric
        id          INTEGER PK
        name        TEXT (unique, e.g. "Net Revenue", "EBITDA")
        unit        TEXT (e.g. "USD-m")

3.  yearly_financial
        company_id      INTEGER FK → company.id
        metric_id       INTEGER FK → financial_metric.id
        year            INTEGER
        amount          REAL        -- stored in millions of USD
        PRIMARY KEY (company_id, metric_id, year)

4.  revenue_component
        id              INTEGER PK
        company_id      INTEGER FK
        year            INTEGER
        component_name  TEXT        -- e.g. "Retail electric price variance"
        amount          REAL        -- millions of USD (may be +/–)

5.  component_reference
        id              INTEGER PK
        component_name  TEXT UNIQUE
        description     TEXT

Only the *Net Revenue* rows for 2016 and 2017 are essential; everything
else is noise to lengthen the reasoning path.
"""

NET_REVENUE_2016 = 6179.0  # millions USD
NET_REVENUE_2017 = 6318.0  # millions USD


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS company (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS financial_metric (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            unit    TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS yearly_financial (
            company_id  INTEGER NOT NULL,
            metric_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            PRIMARY KEY (company_id, metric_id, year),
            FOREIGN KEY (company_id) REFERENCES company(id),
            FOREIGN KEY (metric_id)  REFERENCES financial_metric(id)
        );

        CREATE TABLE IF NOT EXISTS revenue_component (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            component_name  TEXT NOT NULL,
            amount          REAL NOT NULL,
            FOREIGN KEY (company_id) REFERENCES company(id)
        );

        CREATE TABLE IF NOT EXISTS component_reference (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            component_name  TEXT UNIQUE NOT NULL,
            description     TEXT
        );
        """
    )
    conn.commit()


def populate_reference_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1. company table -------------------------------------------------------
    cur.execute("INSERT OR IGNORE INTO company (name) VALUES (?)", ("Entergy Corporation",))
    company_id = cur.execute("SELECT id FROM company WHERE name = ?", ("Entergy Corporation",)).fetchone()[0]

    # 2. financial_metric table ---------------------------------------------
    metrics = [
        ("Net Revenue", "USD-m"),
        ("Operating Income", "USD-m"),
        ("EBITDA", "USD-m"),
        ("Free Cash Flow", "USD-m"),
    ]
    for name, unit in metrics:
        cur.execute(
            "INSERT OR IGNORE INTO financial_metric (name, unit) VALUES (?, ?)",
            (name, unit),
        )
    metric_ids = {
        name: cur.execute("SELECT id FROM financial_metric WHERE name = ?", (name,)).fetchone()[0]
        for name, _ in metrics
    }

    # 3. yearly_financial ----------------------------------------------------
    # Insert multiple years for extra complexity
    years = [2015, 2016, 2017, 2018]

    for yr in years:
        # Net Revenue – we control the true values for 2016 & 2017; others random
        net_rev = {
            2015: round(uniform(5800, 6000), 1),
            2016: NET_REVENUE_2016,
            2017: NET_REVENUE_2017,
            2018: round(uniform(6400, 6600), 1),
        }[yr]
        cur.execute(
            """
            INSERT OR REPLACE INTO yearly_financial (company_id, metric_id, year, amount)
            VALUES (?, ?, ?, ?)
            """,
            (company_id, metric_ids["Net Revenue"], yr, net_rev),
        )

        # Other metrics – random fillers
        cur.execute(
            "INSERT OR REPLACE INTO yearly_financial (company_id, metric_id, year, amount) VALUES (?, ?, ?, ?)",
            (company_id, metric_ids["Operating Income"], yr, round(uniform(1000, 2000), 1)),
        )
        cur.execute(
            "INSERT OR REPLACE INTO yearly_financial (company_id, metric_id, year, amount) VALUES (?, ?, ?, ?)",
            (company_id, metric_ids["EBITDA"], yr, round(uniform(2500, 3500), 1)),
        )
        cur.execute(
            "INSERT OR REPLACE INTO yearly_financial (company_id, metric_id, year, amount) VALUES (?, ?, ?, ?)",
            (company_id, metric_ids["Free Cash Flow"], yr, round(uniform(300, 800), 1)),
        )

    # 4. component_reference -------------------------------------------------
    components_info = [
        ("Retail electric price variance", "Price-related variance in retail electricity sales"),
        ("Regulatory credit – federal tax rate", "Impact of corporate tax rate change"),
        ("Grand Gulf recovery", "Cost recovery related to Grand Gulf facility"),
        ("Louisiana Act 55 savings", "Financing savings under Louisiana Act 55"),
        ("Volume / Weather", "Weather-driven sales variance"),
        ("Other", "Miscellaneous items"),
    ]
    for cname, desc in components_info:
        cur.execute(
            "INSERT OR IGNORE INTO component_reference (component_name, description) VALUES (?, ?)",
            (cname, desc),
        )

    # 5. revenue_component ---------------------------------------------------
    # Insert the components so that their sums match the official net revenue
    components_2016 = [
        ("Retail electric price variance", 91),
        ("Regulatory credit – federal tax rate", 56),
        ("Grand Gulf recovery", 27),
        ("Louisiana Act 55 savings", 17),
        ("Volume / Weather", -61),
        ("Other", 9),
    ]
    components_2017 = []  # not strictly required but we can leave blank or random

    # Helper to persist component rows
    def insert_components(year: int, rows):
        for cname, amt in rows:
            cur.execute(
                """
                INSERT INTO revenue_component (company_id, year, component_name, amount)
                VALUES (?, ?, ?, ?)
                """,
                (company_id, year, cname, float(amt)),
            )

    insert_components(2016, components_2016)
    insert_components(2017, components_2017)

    # Also sprinkle unrelated components for distraction
    for yr in years:
        for _ in range(randint(1, 3)):
            cname = f"Synthetic Noise Component {randint(1, 100)}"
            amt = round(uniform(-100, 100), 1)
            cur.execute(
                "INSERT OR IGNORE INTO component_reference (component_name, description) VALUES (?, ?)",
                (cname, "Irrelevant synthetic noise"),
            )
            cur.execute(
                "INSERT INTO revenue_component (company_id, year, component_name, amount) VALUES (?, ?, ?, ?)",
                (company_id, yr, cname, amt),
            )

    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path of the SQLite database file to create / overwrite.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_reference_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
