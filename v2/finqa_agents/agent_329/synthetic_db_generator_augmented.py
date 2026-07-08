import argparse
import sqlite3
from typing import List, Tuple

"""Synthetic (Augmented) Database Generator for the financial cross-border outstandings scenario.

Compared with the initial version, the information that is needed to compute
consolidated total assets for 2008 is now scattered across several tables and
mixed with additional – irrelevant – data so that an agent has to take a
multi-hop path to reach the final answer.

Schema overview
---------------
1. cross_border_components
        year            INTEGER
        component       TEXT            -- e.g. "deposits_with_banks"
        amount_million  REAL            -- amount for that component, in millions
        PRIMARY KEY (year, component)

   The *total* cross-border outstandings for any given year are obtained by
   summing the component rows for that year.

2. metrics
        year            INTEGER
        metric          TEXT            -- name of the metric, e.g. "cross_border_to_total_assets_pct"
        value           REAL            -- numeric value (percentage stored as a whole number)
        PRIMARY KEY (year, metric)

   Holds many different financial metrics.  The one that matters for the task
   is "cross_border_to_total_assets_pct".

3. domestic_assets  (irrelevant noise)
        year            INTEGER PRIMARY KEY
        amount_million  REAL

4. credit_ratings    (irrelevant noise)
        agency         TEXT
        year           INTEGER
        rating         TEXT
        PRIMARY KEY (agency, year)

Only tables 1 and 2 are required for the answer, but the others are included to
increase the search space.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cross_border_components (
            year INTEGER NOT NULL,
            component TEXT NOT NULL,
            amount_million REAL NOT NULL,
            PRIMARY KEY (year, component)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    # Two extra distraction tables -----------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS domestic_assets (
            year INTEGER PRIMARY KEY,
            amount_million REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS credit_ratings (
            agency TEXT NOT NULL,
            year   INTEGER NOT NULL,
            rating TEXT NOT NULL,
            PRIMARY KEY (agency, year)
        );
        """
    )

    conn.commit()


def populate_cross_border_components(cur: sqlite3.Cursor):
    # Helper to insert rows
    def rows() -> List[Tuple[int, str, float]]:
        data: List[Tuple[int, str, float]] = []
        # Figures are crafted so that the sum for each year matches the total
        # cross-border outstandings from the original scenario.
        components_2008 = [
            (2008, "deposits_with_banks", 3200.0),
            (2008, "loan_lease_financing", 2100.0),
            (2008, "investment_securities", 2580.0),
        ]  # 3200 + 2100 + 2580 = 7 880

        components_2007 = [
            (2007, "deposits_with_banks", 6600.0),
            (2007, "loan_lease_financing", 5400.0),
            (2007, "investment_securities", 5027.0),
        ]  # 17 027

        components_2006 = [
            (2006, "deposits_with_banks", 3400.0),
            (2006, "loan_lease_financing", 2400.0),
            (2006, "investment_securities", 3946.0),
        ]  # 9 746

        # Add a handful of irrelevant components for other years to distract
        noise_components = [
            (2009, "deposits_with_banks", 3500.0),
            (2009, "loan_lease_financing", 2600.0),
            (2009, "investment_securities", 2900.0),
        ]

        for group in (components_2008, components_2007, components_2006, noise_components):
            data.extend(group)
        return data

    cur.executemany(
        "INSERT OR REPLACE INTO cross_border_components VALUES (?, ?, ?);",
        rows(),
    )


def populate_metrics(cur: sqlite3.Cursor):
    metrics_data = [
        # Metric that we really need -------------------
        (2008, "cross_border_to_total_assets_pct", 5.0),
        (2007, "cross_border_to_total_assets_pct", 12.0),
        (2006, "cross_border_to_total_assets_pct", 9.0),
        # Some believable but irrelevant metrics -------
        (2008, "tier1_capital_ratio", 11.2),
        (2007, "tier1_capital_ratio", 10.5),
        (2006, "tier1_capital_ratio", 10.1),
        (2008, "return_on_equity", 13.4),
        (2007, "return_on_equity", 14.1),
        (2006, "return_on_equity", 12.8),
    ]

    cur.executemany("INSERT OR REPLACE INTO metrics VALUES (?, ?, ?);", metrics_data)


def populate_domestic_assets(cur: sqlite3.Cursor):
    domestic_data = [
        (2008, 110000.0),
        (2007, 108500.0),
        (2006, 102300.0),
    ]
    cur.executemany("INSERT OR REPLACE INTO domestic_assets VALUES (?, ?);", domestic_data)


def populate_credit_ratings(cur: sqlite3.Cursor):
    ratings_data = [
        ("S&P", 2008, "AA-"),
        ("Moody's", 2008, "Aa3"),
        ("Fitch", 2008, "AA"),
        ("S&P", 2007, "AA-"),
        ("Moody's", 2007, "Aa3"),
        ("Fitch", 2007, "AA"),
    ]
    cur.executemany("INSERT OR REPLACE INTO credit_ratings VALUES (?, ?, ?);", ratings_data)


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    populate_cross_border_components(cur)
    populate_metrics(cur)
    populate_domestic_assets(cur)
    populate_credit_ratings(cur)
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
