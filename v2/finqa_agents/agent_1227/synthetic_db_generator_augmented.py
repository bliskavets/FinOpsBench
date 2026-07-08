import argparse
import sqlite3
import random
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* generator produces a richer SQLite database than the
minimal version.  It adds dimensional tables, extra (distractor) years,
multiple balance types, and assorted unrelated financial metrics.  The
schema is deliberately more elaborate so that an agent must traverse
more than one hop to retrieve the two figures needed for the final
calculation.

Key tables
~~~~~~~~~~
1. FiscalYear
   id (PK) | year (UNIQUE)

2. UnrecognizedTaxBenefit
   id (PK) | fiscal_year_id (FK) | balance_type ("beginning"/"ending") | amount_millions

3. EffectiveTaxRateImpact
   id (PK) | fiscal_year_id (FK) | impact_millions | description

4. OtherFinancialMetric  (pure distraction)
   id (PK) | fiscal_year_id (FK) | metric_name | amount_millions

Only tables 1‐3 are strictly necessary for answering the question, but
#4 provides noise for additional complexity.
"""

# ---------------------------------------------------------------------------
# Hard-coded core data extracted from the scenario (figures in millions)
# ---------------------------------------------------------------------------

UNRECOGNIZED_BALANCES: Dict[int, Tuple[float, float]] = {
    # year : (beginning_balance, ending_balance)
    2015: (78.7, 74.6),
    2016: (74.6, 75.9),
    2017: (75.9, 61.5),
}

EFFECTIVE_RATE_IMPACT: Dict[int, float] = {
    2015: 59.2,
    2016: 57.5,
    2017: 47.1,
}

# Additional years purely for distraction (values are randomly generated
# but deterministic thanks to a fixed seed)
DISTRACTOR_YEARS: List[int] = [2014, 2018]
random.seed(42)


# ---------------------------------------------------------------------------
# Helper functions to build the schema and populate data
# ---------------------------------------------------------------------------

def create_tables(cursor: sqlite3.Cursor):
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS FiscalYear (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS UnrecognizedTaxBenefit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            balance_type TEXT CHECK(balance_type IN ('beginning','ending')) NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES FiscalYear(id)
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS EffectiveTaxRateImpact (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            impact_millions REAL NOT NULL,
            description TEXT,
            FOREIGN KEY (fiscal_year_id) REFERENCES FiscalYear(id)
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS OtherFinancialMetric (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES FiscalYear(id)
        );
        """
    )


def populate_fiscal_years(cursor: sqlite3.Cursor):
    years = list(UNRECOGNIZED_BALANCES.keys()) + DISTRACTOR_YEARS
    for yr in years:
        cursor.execute("INSERT OR IGNORE INTO FiscalYear(year) VALUES (?);", (yr,))


def get_fiscal_year_id(cursor: sqlite3.Cursor, year: int) -> int:
    cursor.execute("SELECT id FROM FiscalYear WHERE year = ?;", (year,))
    row = cursor.fetchone()
    if row is None:
        raise ValueError(f"Fiscal year {year} not found after insertion.")
    return int(row[0])


def populate_unrecognized_tax_benefit(cursor: sqlite3.Cursor):
    # Real data
    for yr, (begin_balance, end_balance) in UNRECOGNIZED_BALANCES.items():
        fy_id = get_fiscal_year_id(cursor, yr)
        cursor.executemany(
            """INSERT INTO UnrecognizedTaxBenefit
                   (fiscal_year_id, balance_type, amount_millions)
                   VALUES (?, ?, ?);""",
            [
                (fy_id, "beginning", begin_balance),
                (fy_id, "ending", end_balance),
            ],
        )

    # Distractors for 2014 and 2018 with random numbers
    for yr in DISTRACTOR_YEARS:
        fy_id = get_fiscal_year_id(cursor, yr)
        # generate plausible-looking numbers between 50 and 120
        begin = round(random.uniform(60, 120), 1)
        end = round(begin - random.uniform(-10, 10), 1)
        cursor.executemany(
            "INSERT INTO UnrecognizedTaxBenefit (fiscal_year_id, balance_type, amount_millions) VALUES (?, ?, ?);",
            [(fy_id, "beginning", begin), (fy_id, "ending", end)],
        )


def populate_effective_tax_rate_impact(cursor: sqlite3.Cursor):
    # Real data
    for yr, impact in EFFECTIVE_RATE_IMPACT.items():
        fy_id = get_fiscal_year_id(cursor, yr)
        cursor.execute(
            """INSERT INTO EffectiveTaxRateImpact (fiscal_year_id, impact_millions, description)
                   VALUES (?, ?, ?);""",
            (
                fy_id,
                impact,
                "Unrecognized tax benefits that would affect effective rate",
            ),
        )

    # Random impacts for distractor years
    for yr in DISTRACTOR_YEARS:
        fy_id = get_fiscal_year_id(cursor, yr)
        impact = round(random.uniform(20, 90), 1)
        cursor.execute(
            "INSERT INTO EffectiveTaxRateImpact (fiscal_year_id, impact_millions, description) VALUES (?, ?, ?);",
            (
                fy_id,
                impact,
                "Misc. tax adjustments not related to the question",
            ),
        )


def populate_other_metrics(cursor: sqlite3.Cursor):
    metric_names = [
        "total_tax_expense",
        "interest_expense",
        "cash_from_operations",
        "goodwill_impairment",
    ]

    years = list(UNRECOGNIZED_BALANCES.keys()) + DISTRACTOR_YEARS
    for yr in years:
        fy_id = get_fiscal_year_id(cursor, yr)
        for metric in metric_names:
            amount = round(random.uniform(100, 1000), 2)
            cursor.execute(
                "INSERT INTO OtherFinancialMetric (fiscal_year_id, metric_name, amount_millions) VALUES (?, ?, ?);",
                (fy_id, metric, amount),
            )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_augmented_db(db_path: str):
    """Create an augmented synthetic finance database at *db_path*."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)
    populate_fiscal_years(cur)
    populate_unrecognized_tax_benefit(cur)
    populate_effective_tax_rate_impact(cur)
    populate_other_metrics(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)
