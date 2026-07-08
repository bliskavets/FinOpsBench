import argparse
import os
import sqlite3
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the synthetic-database generator intentionally
creates a substantially more elaborate schema than the minimal one that is
strictly required to answer the question.  The goal is to increase the number
of possible reasoning paths (and dead-ends) that an agent could explore while
keeping at least one clean, multi-hop path that leads to the correct
percentage-change answer.

Schema overview (v2 – augmented):
-------------------------------------------------------------
Table: long_term_debt_gross
    year      INTEGER PRIMARY KEY   -- fiscal year
    amount    REAL NOT NULL         -- gross total LT debt (in millions)

Table: debt_adjustments
    year      INTEGER               -- fiscal year
    type      TEXT                  -- e.g. 'unamortized_discount',
                                    --       'current_maturities', …
    amount    REAL NOT NULL         -- adjustment amount (in millions)
    PRIMARY KEY (year, type)

Table: derived_metrics  (contains pre-calculated, but *not* required, metrics)
    year      INTEGER
    metric    TEXT                  -- e.g. 'lt_debt_net_of_discounts'
    value     REAL
    PRIMARY KEY (year, metric)

Table: distraction_financials  (completely irrelevant to the answer)
    year      INTEGER
    line_item TEXT
    value     REAL
    PRIMARY KEY (year, line_item)
-------------------------------------------------------------

The *correct* path to the answer can be either:
  1. Directly query derived_metrics.metric = 'lt_debt_net_of_discounts'; **or**
  2. Compute it at runtime as:  long_term_debt_gross.amount
                               + debt_adjustments.amount (for type =
                                 'unamortized_discount')

Both approaches require at least two hops (retrieve two rows or join two
tables, then compute the percentage change).

Several additional rows and tables are inserted purely as noise to make the
environment richer and to tempt an agent into less useful branches.
"""

# ---------------------------------------------------------------------------
# Constants with the ground-truth numbers extracted from the scenario
# ---------------------------------------------------------------------------
GROSS_DEBT = {
    2011: 6800.0,   # fabricated noise
    2012: 7200.0,   # actual figure from the disclosure
    2013: 7034.0,   # actual figure from the disclosure
    2014: 7190.0,   # fabricated forward-looking noise
}

UNAMORTIZED_DISCOUNTS = {
    2011: -900.0,   # fabricated
    2012: -892.0,   # actual
    2013: -882.0,   # actual
    2014: -910.0,   # fabricated
}

CURRENT_MATURITIES = {
    2011: -120.0,   # fabricated
    2012: -150.0,   # actual (from the table but *not* used for the metric we
                    # need – serves as distractor)
    2013: 0.0,      # none disclosed for 2013 in snippet (simplified)
    2014: -130.0,   # fabricated
}

# Derived metric we actually care about: gross + unamortized_discounts
DERIVED_LT_DEBT_NET_OF_DISCOUNTS = {
    year: GROSS_DEBT[year] + UNAMORTIZED_DISCOUNTS[year]
    for year in GROSS_DEBT
}


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _ensure_parent_dir(path: str):
    parent = os.path.dirname(os.path.abspath(path))
    if parent and not os.path.exists(parent):
        os.makedirs(parent, exist_ok=True)


def _reset_if_exists(path: str):
    if os.path.exists(path):
        os.remove(path)


# ---------------------------------------------------------------------------
# Main database creation routine
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    """(Re)create the augmented synthetic finance database at *db_path*."""
    _ensure_parent_dir(db_path)
    _reset_if_exists(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys just in case (not actually used, but good practice)
    cur.execute("PRAGMA foreign_keys = ON;")

    # ---------------------------------------------------------------------
    # Table definitions
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE long_term_debt_gross (
            year    INTEGER PRIMARY KEY,
            amount  REAL NOT NULL
        );

        CREATE TABLE debt_adjustments (
            year    INTEGER NOT NULL,
            type    TEXT    NOT NULL,
            amount  REAL    NOT NULL,
            PRIMARY KEY (year, type)
        );

        CREATE TABLE derived_metrics (
            year    INTEGER NOT NULL,
            metric  TEXT    NOT NULL,
            value   REAL    NOT NULL,
            PRIMARY KEY (year, metric)
        );

        CREATE TABLE distraction_financials (
            year      INTEGER NOT NULL,
            line_item TEXT    NOT NULL,
            value     REAL    NOT NULL,
            PRIMARY KEY (year, line_item)
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate long_term_debt_gross
    # ---------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO long_term_debt_gross (year, amount) VALUES (?, ?);",
        list(GROSS_DEBT.items()),
    )

    # ---------------------------------------------------------------------
    # Populate debt_adjustments (unamortized discounts *and* current maturities)
    # ---------------------------------------------------------------------
    rows = []
    for year, amt in UNAMORTIZED_DISCOUNTS.items():
        rows.append((year, "unamortized_discount", amt))
    for year, amt in CURRENT_MATURITIES.items():
        rows.append((year, "current_maturities", amt))

    cur.executemany(
        "INSERT INTO debt_adjustments (year, type, amount) VALUES (?, ?, ?);",
        rows,
    )

    # ---------------------------------------------------------------------
    # Populate derived_metrics with the one we actually care about, plus some
    # spurious extra metrics to act as noise.
    # ---------------------------------------------------------------------
    derived_rows = []
    for year, value in DERIVED_LT_DEBT_NET_OF_DISCOUNTS.items():
        derived_rows.append((year, "lt_debt_net_of_discounts", value))
        # Add a bogus but plausible-sounding metric
        bogus_metric_val = value * random.uniform(0.8, 1.2)
        derived_rows.append((year, "bogus_metric_" + str(random.randint(1, 5)), bogus_metric_val))

    cur.executemany(
        "INSERT INTO derived_metrics (year, metric, value) VALUES (?, ?, ?);",
        derived_rows,
    )

    # ---------------------------------------------------------------------
    # Populate distraction_financials with random data points (noise only)
    # ---------------------------------------------------------------------
    random.seed(42)
    distraction_rows = []
    noise_line_items = [
        "operating_income",
        "cash_and_equivalents",
        "goodwill",
        "research_expense",
        "marketing_spend",
    ]
    for year in range(2010, 2015):
        for item in noise_line_items:
            distraction_rows.append((year, item, round(random.uniform(100, 5000), 2)))

    cur.executemany(
        "INSERT INTO distraction_financials (year, line_item, value) VALUES (?, ?, ?);",
        distraction_rows,
    )

    # Commit and close
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance SQLite database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
    print(f"Augmented synthetic database successfully created at {args.output}")


if __name__ == "__main__":
    main()
