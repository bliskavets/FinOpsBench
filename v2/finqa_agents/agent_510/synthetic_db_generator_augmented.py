import argparse
import sqlite3
import os

"""
This generator produces a *richer* finance-oriented SQLite database than the
minimal version.  The schema is intentionally more granular so that answering
our single evaluation question ( ‟What % of 2013 planned cap-ex represents of
2012 free cash-flow?” ) requires several joins / aggregations rather than a
single lookup.

Schema (high-level)
===================
1. companies
     id INTEGER PRIMARY KEY
     name TEXT UNIQUE

2. cash_flow_components
     company_id  INTEGER  – FK → companies(id)
     year        INTEGER
     component   TEXT      – one of ('operating_activities',
                                     'investing_activities',
                                     'dividends_paid')
     amount_millions REAL  – stored as ABSOLUTE magnitude (e.g. 3633 for cash
                              *used* in investing activities)
     PRIMARY KEY (company_id, year, component)

3. planned_capital_investments
     company_id INTEGER  – FK → companies(id)
     year       INTEGER
     planned_investment_billions REAL
     PRIMARY KEY (company_id, year)

Several *distractor* rows (different company, different years) are added to
increase the search space.
"""


def create_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # -------------------------------
    # Create tables
    # -------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE cash_flow_components (
            company_id INTEGER,
            year       INTEGER,
            component  TEXT,
            amount_millions REAL,
            PRIMARY KEY (company_id, year, component),
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE planned_capital_investments (
            company_id INTEGER,
            year       INTEGER,
            planned_investment_billions REAL,
            PRIMARY KEY (company_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )

    # -------------------------------
    # Seed data – Our target company & a distractor company
    # -------------------------------

    companies = [
        (1, "ACME Rail"),           # the company referenced in the scenario
        (2, "Globex Logistics"),    # distractor
    ]
    cur.executemany("INSERT INTO companies(id, name) VALUES(?, ?);", companies)

    # ---  Cash-flow components for ACME Rail (company_id=1) ---------------
    cash_flow_rows = [
        # ACME Rail – 2012 (values from scenario)
        (1, 2012, "operating_activities", 6161.0),
        (1, 2012, "investing_activities", 3633.0),   # cash *used*; stored positive magnitude
        (1, 2012, "dividends_paid",      1146.0),

        # ACME Rail – 2011 (distractor year)
        (1, 2011, "operating_activities", 5873.0),
        (1, 2011, "investing_activities", 3119.0),
        (1, 2011, "dividends_paid",       837.0),

        # Globex Logistics – 2012 (distractor company)
        (2, 2012, "operating_activities", 4500.0),
        (2, 2012, "investing_activities", 2100.0),
        (2, 2012, "dividends_paid",       300.0),
    ]
    cur.executemany(
        "INSERT INTO cash_flow_components(company_id, year, component, amount_millions) "
        "VALUES(?, ?, ?, ?);",
        cash_flow_rows,
    )

    # --- Planned capital investments -------------------------------------
    planned_capex_rows = [
        # ACME Rail target
        (1, 2013, 3.6),
        # Distractors
        (1, 2012, 2.9),
        (2, 2013, 1.8),
    ]
    cur.executemany(
        "INSERT INTO planned_capital_investments(company_id, year, planned_investment_billions) "
        "VALUES(?, ?, ?);",
        planned_capex_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database",
    )
    args = parser.parse_args()

    create_database(args.output)
