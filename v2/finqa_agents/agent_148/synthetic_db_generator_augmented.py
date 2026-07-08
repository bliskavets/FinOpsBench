import argparse
import os
import sqlite3
from random import uniform, randint, choice


############################
# Augmented DB GENERATOR   #
############################

"""
This generator creates a *larger* and *more relational* SQLite database than the
one used in the basic environment.  The aim is to keep the information required
for answering the question (percentage of growth in net revenue attributable to
net-wholesale revenue) while adding extra tables, links and noise so that an
agent has to follow a longer reasoning chain and ignore irrelevant data.

High-level schema (simplified):

    years(year_id PK, year TEXT UNIQUE)
    metrics(metric_id PK, name TEXT UNIQUE, category TEXT)
    financial_metric_values(year_id FK, metric_id FK, value REAL, unit TEXT,
                            PRIMARY KEY(year_id, metric_id))

    variance_types(var_type_id PK, description TEXT UNIQUE)  -- e.g. YoY, QoQ …
    variance_summary(metric_id FK, var_type_id FK, amount REAL, unit TEXT,
                     PRIMARY KEY(metric_id, var_type_id))

    variance_breakdown(breakdown_id PK, metric_id FK, component TEXT,
                       amount REAL, unit TEXT)                -- noise helper

Only a *subset* of rows is really needed to solve the task but many more rows
are inserted to increase complexity.
"""


DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _maybe_remove(path: str):
    if os.path.exists(path):
        os.remove(path)


def _connect(path: str):
    return sqlite3.connect(path)


# ---------------------------------------------------------------------------
# Data preparation
# ---------------------------------------------------------------------------

def _seed_years(cur):
    years = ["2007", "2008", "2009", "2010", "2011", "2012"]
    cur.executemany(
        "INSERT INTO years(year, year_id) VALUES (?, ?);",
        [(y, idx + 1) for idx, y in enumerate(years)],
    )


def _seed_metrics(cur):
    """Insert a mixture of relevant and irrelevant metrics."""

    metric_rows = [
        (1, "net_revenue", "income_statement"),
        (2, "net_wholesale_revenue", "segment"),
        (3, "retail_electric_price", "pricing"),
        (4, "purchased_power_capacity", "cost"),
        (5, "securitization_transition_charge", "financing"),
        (6, "volume_weather", "demand"),
    ]
    cur.executemany(
        "INSERT INTO metrics(metric_id, name, category) VALUES (?, ?, ?);",
        metric_rows,
    )


def _seed_financial_values(cur):
    """Populate financial_metric_values with realistic as well as noisy data."""
    # Map helper
    year_id_map = {y: idx + 1 for idx, y in enumerate(["2007", "2008", "2009", "2010", "2011", "2012"])}

    # Relevant rows (exact values for the task)
    main_rows = [
        (year_id_map["2009"], 1, 485.1, "million"),  # net_revenue 2009
        (year_id_map["2010"], 1, 540.2, "million"),  # net_revenue 2010
    ]

    # Add random noise for other years/metrics
    noise_rows = []
    for year in ["2007", "2008", "2011", "2012"]:
        for metric_id in range(1, 7):
            noise_rows.append(
                (year_id_map[year], metric_id, round(uniform(100, 900), 1), "million")
            )
    for year in ["2009", "2010"]:
        for metric_id in range(2, 7):  # skip net_revenue (id 1) because we already inserted
            noise_rows.append(
                (year_id_map[year], metric_id, round(uniform(-100, 300), 1), "million")
            )

    cur.executemany(
        """
        INSERT INTO financial_metric_values(year_id, metric_id, value, unit)
        VALUES (?, ?, ?, ?);
        """,
        main_rows + noise_rows,
    )


def _seed_variances(cur):
    # variance_types – we only need YoY for the task, but we add more
    var_types = [(1, "yoy"), (2, "qoq"), (3, "sequential")]
    cur.executemany(
        "INSERT INTO variance_types(var_type_id, description) VALUES (?, ?);",
        var_types,
    )

    # Relevant variance for net_wholesale_revenue (metric_id 2, var_type_id 1)
    summary_rows = [
        (2, 1, 27.7, "million"),
    ]

    # Insert a bunch of irrelevant variance summaries
    for metric_id in range(1, 7):
        for var_type_id in [2, 3]:
            summary_rows.append(
                (metric_id, var_type_id, round(uniform(-80, 80), 1), "million")
            )
    for metric_id in [1, 3, 4, 5, 6]:
        # create YoY summaries that are NOT directly the answer
        summary_rows.append(
            (metric_id, 1, round(uniform(-60, 120), 1), "million")
        )

    cur.executemany(
        """
        INSERT INTO variance_summary(metric_id, var_type_id, amount, unit)
        VALUES (?, ?, ?, ?);
        """,
        summary_rows,
    )

    # Populate breakdown table with distractor components
    components = [
        "customer_growth",
        "weather_effect",
        "fuel_price_change",
        "contract_adjustment",
        "regulatory_credit",
    ]
    breakdown_rows = []
    breakdown_id = 1
    for metric_id in range(1, 7):
        for comp in components:
            breakdown_rows.append(
                (breakdown_id, metric_id, comp, round(uniform(-20, 20), 1), "million")
            )
            breakdown_id += 1
    cur.executemany(
        """
        INSERT INTO variance_breakdown(breakdown_id, metric_id, component, amount, unit)
        VALUES (?, ?, ?, ?, ?);
        """,
        breakdown_rows,
    )


# ---------------------------------------------------------------------------
# Database creation
# ---------------------------------------------------------------------------

def create_augmented_database(path: str):
    _maybe_remove(path)
    conn = _connect(path)
    cur = conn.cursor()

    # Create tables
    cur.executescript(
        """
        CREATE TABLE years (
            year_id INTEGER PRIMARY KEY,
            year TEXT UNIQUE NOT NULL
        );

        CREATE TABLE metrics (
            metric_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL
        );

        CREATE TABLE financial_metric_values (
            year_id INTEGER,
            metric_id INTEGER,
            value REAL NOT NULL,
            unit TEXT NOT NULL,
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY(year_id) REFERENCES years(year_id),
            FOREIGN KEY(metric_id) REFERENCES metrics(metric_id)
        );

        CREATE TABLE variance_types (
            var_type_id INTEGER PRIMARY KEY,
            description TEXT UNIQUE NOT NULL
        );

        CREATE TABLE variance_summary (
            metric_id INTEGER,
            var_type_id INTEGER,
            amount REAL NOT NULL,
            unit TEXT NOT NULL,
            PRIMARY KEY (metric_id, var_type_id),
            FOREIGN KEY(metric_id) REFERENCES metrics(metric_id),
            FOREIGN KEY(var_type_id) REFERENCES variance_types(var_type_id)
        );

        CREATE TABLE variance_breakdown (
            breakdown_id INTEGER PRIMARY KEY,
            metric_id INTEGER,
            component TEXT NOT NULL,
            amount REAL NOT NULL,
            unit TEXT NOT NULL,
            FOREIGN KEY(metric_id) REFERENCES metrics(metric_id)
        );
        """
    )

    # Seed data
    _seed_years(cur)
    _seed_metrics(cur)
    _seed_financial_values(cur)
    _seed_variances(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic financial SQLite database."
    )
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite DB will be created/overwritten.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
