import argparse
import os
import sqlite3
from random import randint, uniform, choice

"""
Augmented synthetic database generator for the finance scenario.
Compared with the basic generator, the data model is richer and split
across multiple tables, introducing additional hops and potential
"noise" attributes that can mis–lead a naïve agent.

Schema overview:
1. business_units(id, name, region, segment)
2. metrics(id, name, category, description)
3. financial_facts(id, business_unit_id, metric_id, year, value_million, currency)
4. fx_rates(id, year, currency, usd_rate)              -- FX distraction
5. comments(id, fact_id, note)                         -- More noise

Only a subset of rows is actually necessary to answer the target
question (the 2008 catastrophe_losses and prior_period_development for
"Insurance North American").  All other rows exist to increase the
search space.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

#########################
# Schema creation       #
#########################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS business_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            region TEXT,
            segment TEXT
        );

        CREATE TABLE IF NOT EXISTS metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category TEXT,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS financial_facts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_unit_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            value_million REAL NOT NULL,
            currency TEXT NOT NULL DEFAULT 'USD',
            FOREIGN KEY (business_unit_id) REFERENCES business_units(id),
            FOREIGN KEY (metric_id)        REFERENCES metrics(id)
        );

        /* A completely superfluous table meant to distract tools. */
        CREATE TABLE IF NOT EXISTS fx_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            currency TEXT NOT NULL,
            usd_rate REAL NOT NULL      -- number of currency units per USD
        );

        /* Optional comments on facts – pure noise */
        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fact_id INTEGER NOT NULL,
            note TEXT,
            FOREIGN KEY (fact_id) REFERENCES financial_facts(id)
        );
        """
    )
    conn.commit()

#########################
# Data population       #
#########################

def _insert_business_units(cur):
    units = [
        ("Insurance North American", "North America", "Commercial P&C"),
        ("Insurance North American – Life", "North America", "Life"),
        ("Insurance International", "Global", "Commercial P&C"),
        ("ACE USA", "North America", "Retail"),
        ("ACE Bermuda", "Bermuda", "Specialty"),
        ("Reinsurance Global", "Global", "Reinsurance"),
        ("Insurance Europe", "Europe", "Commercial P&C"),
    ]
    cur.executemany(
        "INSERT INTO business_units (name, region, segment) VALUES (?, ?, ?);",
        units,
    )


def _insert_metrics(cur):
    metric_rows = [
        ("catastrophe_losses", "losses", "Losses arising from catastrophes, reported gross and net."),
        ("prior_period_development", "adjustments", "Net development on reserves from prior accident years."),
        ("gross_premiums_written", "topline", "Total premiums written before deductions."),
        ("net_premiums_earned", "topline", "Premiums recognized as earned."),
        ("underwriting_income", "profit", "Underwriting income before tax."),
    ]
    cur.executemany(
        "INSERT INTO metrics (name, category, description) VALUES (?, ?, ?);",
        metric_rows,
    )


def _fetch_ids(cur, table: str):
    cur.execute(f"SELECT id, name FROM {table};")
    return {name: _id for _id, name in cur.fetchall()}


def _insert_financial_facts(cur):
    bu_ids = _fetch_ids(cur, "business_units")
    metric_ids = _fetch_ids(cur, "metrics")

    rows = []

    # Core rows needed for the correct answer
    rows.append((bu_ids["Insurance North American"], metric_ids["catastrophe_losses"], 2008, 298.0, "USD"))
    rows.append((bu_ids["Insurance North American"], metric_ids["prior_period_development"], 2008, 351.0, "USD"))

    # Historical data – same unit, other years
    for yr, cat, ppd in [
        (2007, 16.0, -9.0),
        (2006, 0.0, -65.0),
        (2009, 112.0, -5.0),
    ]:
        rows.append((bu_ids["Insurance North American"], metric_ids["catastrophe_losses"], yr, cat, "USD"))
        rows.append((bu_ids["Insurance North American"], metric_ids["prior_period_development"], yr, ppd, "USD"))

    # Noise rows across other business units, years, and metrics
    other_bu = [k for k in bu_ids.keys() if k != "Insurance North American"]
    other_metrics = [m for m in metric_ids.keys()]

    for bu in other_bu:
        for yr in range(2005, 2011):
            for m in other_metrics:
                # Skip creating the core pair again to reduce accidental shortcuts
                if bu == "ACE USA" and yr == 2008 and m in ("catastrophe_losses", "prior_period_development"):
                    val = 40.0 if m == "catastrophe_losses" else 12.0
                else:
                    # Generate random-ish noise between -100 and 500
                    val = round(uniform(-100, 500), 2)
                currency = choice(["USD", "EUR", "GBP"])
                rows.append((bu_ids[bu], metric_ids[m], yr, val, currency))

    cur.executemany(
        """
        INSERT INTO financial_facts (business_unit_id, metric_id, year, value_million, currency)
        VALUES (?, ?, ?, ?, ?);
        """,
        rows,
    )


def _insert_fx_rates(cur):
    # Simple USD rates for distraction purposes
    for yr in range(2005, 2011):
        for ccy, rate in [("USD", 1.0), ("EUR", round(uniform(0.8, 0.95), 4)), ("GBP", round(uniform(0.6, 0.8), 4))]:
            cur.execute(
                "INSERT INTO fx_rates (year, currency, usd_rate) VALUES (?, ?, ?);",
                (yr, ccy, rate),
            )


def _insert_comments(cur):
    # Attach a random comment to some facts (pure noise)
    cur.execute("SELECT id FROM financial_facts ORDER BY RANDOM() LIMIT 100;")
    sampled_ids = [r[0] for r in cur.fetchall()]
    for fid in sampled_ids:
        note = choice([
            "Reviewed by actuarial team.",
            "Subject to restatement pending audit.",
            "Preliminary figure.",
            "Rounded for disclosure.",
        ])
        cur.execute(
            "INSERT INTO comments (fact_id, note) VALUES (?, ?);",
            (fid, note),
        )


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    _insert_business_units(cur)
    _insert_metrics(cur)
    _insert_financial_facts(cur)
    _insert_fx_rates(cur)
    _insert_comments(cur)
    conn.commit()

#########################
# Entrypoint            #
#########################

def generate_augmented_db(db_path: str = DB_DEFAULT_PATH):
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Path where the augmented SQLite DB should be stored.")
    args = parser.parse_args()

    generate_augmented_db(args.output)


if __name__ == "__main__":
    main()