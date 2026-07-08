#!/usr/bin/env python3
"""
synthetic_db_generator_augmented.py
-----------------------------------
Builds a richer, more convoluted SQLite database than the original
`synthetic_db_generator.py`.  The structure purposefully scatters the
information required to compute interest expense across generic tables and
adds plenty of distracting data so that an agent must locate and combine the
relevant facts.

Schema (v2 – augmented):
    1. financial_metrics
        id INTEGER PRIMARY KEY AUTOINCREMENT
        year INTEGER
        metric TEXT            -- e.g. "interest_incurred", "capitalized_interest"
        value REAL             -- numeric value (in $ millions)
        segment TEXT           -- optional text; NULL for company-wide data

    2. currency_rates          -- completely irrelevant to the target question
        id INTEGER PRIMARY KEY AUTOINCREMENT
        year INTEGER
        currency TEXT          -- e.g. "EUR", "JPY"
        usd_rate REAL          -- fictitious FX rate for the year

    3. note_lookup             -- another red-herring table
        note_id INTEGER PRIMARY KEY
        note_title TEXT
        note_description TEXT

Only the rows in `financial_metrics` having
metric ∈ {"interest_incurred", "capitalized_interest"} **and** segment IS NULL
for the fiscal years 2016-2018 are actually needed to compute the answer.  The
other rows are noise.
"""

import argparse
import sqlite3
from pathlib import Path
from random import uniform, randint, choice


###############################################################################
# Core data that is TRUE and REQUIRED for the task
###############################################################################
TRUE_INTEREST_DATA = {
    2016: {"interest_incurred": 147.9, "capitalized_interest": 32.7},
    2017: {"interest_incurred": 139.6, "capitalized_interest": 19.0},
    2018: {"interest_incurred": 150.0, "capitalized_interest": 19.5},
}

###############################################################################
# Helper functions for populating noise
###############################################################################

def _random_fx_rate():
    """Return a pseudo-random FX rate between 0.5 and 1.5."""
    return round(uniform(0.5, 1.5), 4)


def _insert_noise_financial_metrics(cur: sqlite3.Cursor):
    """Insert a variety of irrelevant financial metrics to mislead an agent."""
    noise_metrics = [
        "revenue",
        "operating_income",
        "cash_and_equivalents",
        "debt_outstanding",
        "interest_income",  # similar wording but NOT what we need
    ]
    for year in range(2013, 2021):
        for metric in noise_metrics:
            # Place some values on random company segments to complicate filtering
            segment = choice([None, "EMEA", "APAC", "LATAM"])
            value = round(uniform(50, 5000), 1)
            cur.execute(
                """INSERT INTO financial_metrics (year, metric, value, segment)
                   VALUES (?, ?, ?, ?);""",
                (year, metric, value, segment),
            )


def _insert_noise_currency_rates(cur: sqlite3.Cursor):
    currencies = ["EUR", "JPY", "GBP", "CHF", "CAD"]
    for year in range(2010, 2022):
        for ccy in currencies:
            cur.execute(
                """INSERT INTO currency_rates (year, currency, usd_rate)
                   VALUES (?, ?, ?);""",
                (year, ccy, _random_fx_rate()),
            )


def _insert_noise_notes(cur: sqlite3.Cursor):
    notes = [
        (10, "Goodwill", "Information about goodwill impairment tests."),
        (11, "Intangible Assets", "Breakdown of trade names and other intangibles."),
        (16, "Retirement Benefits", "Details about the company pension plans."),
        (23, "Supplemental Information", "Miscellaneous disclosures."),
    ]
    cur.executemany(
        "INSERT INTO note_lookup (note_id, note_title, note_description) VALUES (?, ?, ?);",
        notes,
    )

###############################################################################
# Database build routine
###############################################################################

def build_database(db_path: Path):
    # Fresh build
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Create tables
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE financial_metrics (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            year     INTEGER,
            metric   TEXT,
            value    REAL,
            segment  TEXT
        );

        CREATE TABLE currency_rates (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            year     INTEGER,
            currency TEXT,
            usd_rate REAL
        );

        CREATE TABLE note_lookup (
            note_id          INTEGER PRIMARY KEY,
            note_title       TEXT,
            note_description TEXT
        );
        """
    )

    # ---------------------------------------------------------------------
    # Insert **true** interest data (needed for the task)
    # ---------------------------------------------------------------------
    for year, metrics in TRUE_INTEREST_DATA.items():
        for metric_name, value in metrics.items():
            cur.execute(
                "INSERT INTO financial_metrics (year, metric, value, segment) VALUES (?, ?, ?, NULL);",
                (year, metric_name, value),
            )

    # ---------------------------------------------------------------------
    # Insert plenty of distracting noise
    # ---------------------------------------------------------------------
    _insert_noise_financial_metrics(cur)
    _insert_noise_currency_rates(cur)
    _insert_noise_notes(cur)

    conn.commit()
    conn.close()


###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the SQLite database file.",
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()