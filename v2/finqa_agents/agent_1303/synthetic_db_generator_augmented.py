import argparse
import os
import sqlite3
import random

"""
Augmented synthetic database generator for the financial scenario.

We intentionally create a richer schema than the minimal version in order to
increase the reasoning depth required from an agent.  Data that allows the
correct answer to be derived are stored under the business unit called
"Consolidated".  Several decoy business units and extra metrics / years are
also inserted to make the environment more challenging.

Schema
------
1. metrics
       id        INTEGER PRIMARY KEY AUTOINCREMENT
       name      TEXT UNIQUE NOT NULL                -- e.g. "non_interest_revenue"
       category  TEXT                                -- e.g. "revenue"

2. business_units
       id        INTEGER PRIMARY KEY AUTOINCREMENT
       name      TEXT UNIQUE NOT NULL                -- e.g. "Retail Brokerage"

3. business_unit_metrics
       business_unit_id  INTEGER  NOT NULL           -- FK -> business_units.id
       year              INTEGER  NOT NULL
       metric_id         INTEGER  NOT NULL           -- FK -> metrics.id
       value             REAL     NOT NULL           -- numeric figure (in millions)
       PRIMARY KEY (business_unit_id, year, metric_id)

Only a subset of the rows correspond to the values relevant for the task
(non-interest revenue and total revenues net of interest expense for 2009 under
"Consolidated").  All other rows are distractors.
"""

def create_schema(cursor):
    cursor.execute(
        """
        CREATE TABLE metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE business_units (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE business_unit_metrics (
            business_unit_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (business_unit_id, year, metric_id),
            FOREIGN KEY (business_unit_id) REFERENCES business_units(id),
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )


def populate_static_reference_data(cursor):
    """Insert rows into `metrics` and `business_units` tables."""

    metrics = [
        ("non_interest_revenue", "revenue"),
        ("net_interest_revenue", "revenue"),
        ("total_revenues_net_of_interest_expense", "revenue"),
        ("operating_expenses", "expense"),
        ("net_credit_losses", "expense"),
    ]
    cursor.executemany(
        "INSERT INTO metrics (name, category) VALUES (?, ?);",
        metrics,
    )

    business_units = [
        "Retail Brokerage",
        "Asset Management",
        "Corporate",
        "Consolidated",  # the unit that aggregates the group – holds the correct numbers
    ]
    cursor.executemany(
        "INSERT INTO business_units (name) VALUES (?);",
        [(name,) for name in business_units],
    )


def _get_id(cursor, table: str, name: str) -> int:
    cursor.execute(f"SELECT id FROM {table} WHERE name = ?;", (name,))
    row = cursor.fetchone()
    if row is None:
        raise ValueError(f"No row in '{table}' with name = '{name}'")
    return int(row[0])


def populate_metric_values(cursor):
    # Convenience look-ups
    nir_id = _get_id(cursor, "metrics", "non_interest_revenue")
    trn_ie_id = _get_id(cursor, "metrics", "total_revenues_net_of_interest_expense")

    consolidated_id = _get_id(cursor, "business_units", "Consolidated")
    retail_id = _get_id(cursor, "business_units", "Retail Brokerage")
    asset_id = _get_id(cursor, "business_units", "Asset Management")
    corp_id = _get_id(cursor, "business_units", "Corporate")

    # --------------  Values relevant for the task -------------- #
    relevant_rows = [
        #   (business_unit_id, year, metric_id, value)
        (consolidated_id, 2009, nir_id, 14703.0),
        (consolidated_id, 2009, trn_ie_id, 15135.0),
    ]

    # --------------  Distractor & additional data -------------- #
    random.seed(42)
    years = [2007, 2008, 2009]
    other_metric_ids = [nir_id, trn_ie_id]

    # create pseudo-random values for each unit / year / metric (excluding already set rows)
    for unit_id in [retail_id, asset_id, corp_id]:
        for year in years:
            for m_id in other_metric_ids:
                # Skip year 2009 Retail/Asset/Corp for nir & trn_ie that would equal consolidated
                if (unit_id, year, m_id) in [tuple(r[:3]) for r in relevant_rows]:
                    continue
                # generate plausible distractor values
                base = random.uniform(500, 8000)
                multiplier = 1.2 if m_id == trn_ie_id else 1.0
                val = round(base * multiplier, 2)
                relevant_rows.append((unit_id, year, m_id, val))

    # Also fill consolidated for 2007 & 2008 with coherent but irrelevant figures
    consolidated_distractors = [
        (consolidated_id, 2008, nir_id, 7199.0),
        (consolidated_id, 2008, trn_ie_id, 8423.0),
        (consolidated_id, 2007, nir_id, 9751.0),
        (consolidated_id, 2007, trn_ie_id, 10659.0),
    ]
    relevant_rows.extend(consolidated_distractors)

    cursor.executemany(
        "INSERT INTO business_unit_metrics (business_unit_id, year, metric_id, value)"
        " VALUES (?, ?, ?, ?);",
        relevant_rows,
    )


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to SQLite database file to create.",
    )
    args = parser.parse_args()

    # Ensure idempotency
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # Build schema & populate
    create_schema(cur)
    populate_static_reference_data(cur)
    populate_metric_values(cur)

    conn.commit()
    conn.close()
    print(f"Augmented synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
