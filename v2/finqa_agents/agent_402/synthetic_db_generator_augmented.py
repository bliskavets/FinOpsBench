import argparse
import sqlite3
import os
import random

"""
Augmented synthetic database generator
-------------------------------------
Compared with the minimal database produced in step 2, this augmented version
adds additional tables and distracting data so that the agent has to traverse
more indirections to obtain the figures that matter.

Schema overview
===============
1. metrics               – reference table listing every accounting metric.
2. metric_values         – value (in millions USD) of a metric for a fiscal year.
3. divisions             – fake business divisions (adds noise).
4. division_metric_values– division–level metric values (irrelevant to the task).
5. currency_rates        – yearly FX rates for various currencies (noise).
6. glossary              – textual glossary entries (irrelevant).

Only the combination of the 1st and 2nd tables is required to answer the
question, but everything else is there to make the environment
non-trivial.
"""

def build_db(path: str):
    # Overwrite existing DB so that repeated runs are deterministic
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    ############################
    # Core accounting structure#
    ############################
    cur.execute(
        """
        CREATE TABLE metrics (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metric_values (
            metric_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            PRIMARY KEY (metric_id, year),
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )

    ##################################
    # Auxiliary / distracting tables #
    ##################################
    cur.execute(
        """
        CREATE TABLE divisions (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE division_metric_values (
            division_id INTEGER NOT NULL,
            metric_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            PRIMARY KEY (division_id, metric_id, year),
            FOREIGN KEY (division_id) REFERENCES divisions(id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE currency_rates (
            year INTEGER NOT NULL,
            currency_code TEXT NOT NULL,
            usd_rate REAL NOT NULL,
            PRIMARY KEY (year, currency_code)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE glossary (
            term TEXT PRIMARY KEY,
            definition TEXT
        );
        """
    )

    ########################################
    # Populate the core data for the task  #
    ########################################
    metrics = [
        (
            "changes_in_assets_liabilities_net",
            "Net change in assets and liabilities, adjusted for acquisitions and divestitures."
        ),
        ("net_cash_from_operations", "Net cash provided by operating activities."),
        ("capex", "Capital expenditures."),
        ("free_cash_flow", "Free cash flow."),
    ]

    cur.executemany("INSERT INTO metrics (name, description) VALUES (?, ?);", metrics)

    # Retrieve generated metric IDs for later insertion
    cur.execute("SELECT id, name FROM metrics;")
    metric_id_map = {name: mid for (mid, name) in cur.fetchall()}

    # Insert yearly amounts for **all** metrics (some are irrelevant)
    metric_values_rows = []

    # True values for the target metric (the only ones that matter for the answer)
    target_values = {2016: 205.2, 2015: 316.7, 2014: 295.6}
    target_id = metric_id_map["changes_in_assets_liabilities_net"]
    for yr, val in target_values.items():
        metric_values_rows.append((target_id, yr, val))

    # Populate other metrics with random but plausible numbers
    random.seed(42)
    for other_metric in ("net_cash_from_operations", "capex", "free_cash_flow"):
        mid = metric_id_map[other_metric]
        for yr in (2014, 2015, 2016):
            val = round(random.uniform(100, 2000), 1)
            metric_values_rows.append((mid, yr, val))

    cur.executemany(
        "INSERT INTO metric_values (metric_id, year, amount_million) VALUES (?,?,?);",
        metric_values_rows,
    )

    ############################################
    # Fill auxiliary tables with noisy content #
    ############################################
    divisions = [("Waste Services",), ("Recycling",), ("Renewable Energy",), ("Corporate",)]
    cur.executemany("INSERT INTO divisions (name) VALUES (?);", divisions)

    # Random division-level numbers (pure noise)
    cur.execute("SELECT id FROM divisions;")
    div_ids = [row[0] for row in cur.fetchall()]
    div_metric_rows = []
    for div_id in div_ids:
        for mid in metric_id_map.values():
            for yr in (2014, 2015, 2016):
                val = round(random.uniform(10, 500), 2)
                div_metric_rows.append((div_id, mid, yr, val))
    cur.executemany(
        "INSERT INTO division_metric_values (division_id, metric_id, year, amount_million) VALUES (?,?,?,?);",
        div_metric_rows,
    )

    # Currency rates – making sure they look realistic but irrelevant
    currency_rows = []
    currencies = {"EUR": 0.9, "GBP": 0.78, "JPY": 110.0, "CAD": 1.32}
    for yr in (2014, 2015, 2016):
        for code, base_rate in currencies.items():
            # add small fluctuation per year
            rate = round(base_rate * (1 + random.uniform(-0.05, 0.05)), 4)
            currency_rows.append((yr, code, rate))
    cur.executemany(
        "INSERT INTO currency_rates (year, currency_code, usd_rate) VALUES (?,?,?);",
        currency_rows,
    )

    # Glossary entries (textual distraction)
    glossary_rows = [
        ("DSO", "Days Sales Outstanding – accounts-receivable metric."),
        ("Operating Cash Flow", "Cash generated from normal business operations."),
        ("CapEx", "Capital Expenditures."),
    ]
    cur.executemany("INSERT INTO glossary (term, definition) VALUES (?, ?);", glossary_rows)

    #################################
    # Commit and close the database #
    #################################
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()