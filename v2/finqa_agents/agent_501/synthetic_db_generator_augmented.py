import argparse
import os
import sqlite3
import random

"""
synthetic_db_generator_augmented.py
--------------------------------------------------
This *augmented* version of the DB generator builds a noticeably richer schema
than the minimal one created in step-2.  The information required to compute
2006 net profit-margin is now scattered across multiple tables and a few
irrelevant extra rows/years are injected to raise the noise-to-signal ratio.

Schema overview
---------------
1. revenue_breakdown
      year INTEGER   |  category TEXT             |  value REAL
      ---------------------------------------------------------
      Example categories:  'product_revenue', 'service_revenue', 'discounts'

2. income_components
      year INTEGER   |  component TEXT            |  value REAL
      ---------------------------------------------------------
      Example components: 'net_income', 'gross_profit', etc.

The key figures for 2006 are *not* stored directly as single rows – an agent
will need to (i) aggregate the appropriate revenue components in order to
recover Net Revenue and (ii) fetch Net Income from the income_components
spread.  All other years contain distractor values so that naïve strategies
(e.g., grabbing the first row returned) are likely to fail.
"""

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------


def create_schema(cursor: sqlite3.Cursor):
    """Create the two core tables for the augmented dataset."""
    cursor.executescript(
        """
        DROP TABLE IF EXISTS revenue_breakdown;
        DROP TABLE IF EXISTS income_components;

        CREATE TABLE revenue_breakdown (
            year     INTEGER NOT NULL,
            category TEXT    NOT NULL,
            value    REAL    NOT NULL,
            PRIMARY KEY (year, category)
        );

        CREATE TABLE income_components (
            year      INTEGER NOT NULL,
            component TEXT    NOT NULL,
            value     REAL    NOT NULL,
            PRIMARY KEY (year, component)
        );
        """
    )


def insert_augmented_data(cursor: sqlite3.Cursor):
    """Populate the database with both the essential figures and noisy extras."""

    # ---- 1) 2006 TRUE DATA (required for the question) ----------------------
    # Net Revenue needs to equal 524,340 after aggregation.
    rev_2006 = [
        (2006, "product_revenue", 430000.0),
        (2006, "service_revenue", 120000.0),
        (2006, "discounts", 25660.0),  # to be *subtracted*
    ]

    income_2006 = [
        (2006, "net_income", 28649.0),  # figure needed for margin
        # extra noise components – values are fabricated but plausible
        (2006, "gross_profit", 320000.0),
        (2006, "operating_expenses", 270000.0),
        (2006, "tax_expense", 15000.0),
    ]

    # ---- 2) DISTRACTOR DATA FOR OTHER YEARS ---------------------------------
    # Years 2004-2008 w/ random but reasonable numbers to confuse simple logic.
    # These are *not* part of the correct computation.
    distract_rev = []
    distract_inc = []
    for year in [2004, 2005, 2007, 2008]:
        # random but deterministicish via seed
        random.seed(year)
        product = random.randint(300000, 600000)
        service = random.randint(50000, 150000)
        discounts = random.randint(10000, 50000)
        distract_rev.extend(
            [
                (year, "product_revenue", float(product)),
                (year, "service_revenue", float(service)),
                (year, "discounts", float(discounts)),
            ]
        )
        # net income loosely tied to sales but randomised
        ni = round((product + service - discounts) * random.uniform(0.03, 0.09), 2)
        distract_inc.append((year, "net_income", ni))

    # ---- 3) Bulk insert ------------------------------------------------------
    cursor.executemany(
        "INSERT INTO revenue_breakdown VALUES (?,?,?);",
        rev_2006 + distract_rev,
    )
    cursor.executemany(
        "INSERT INTO income_components VALUES (?,?,?);",
        income_2006 + distract_inc,
    )


# -----------------------------------------------------------------------------
# Main entry point
# -----------------------------------------------------------------------------

def build_db(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    insert_augmented_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate the augmented synthetic finance SQLite DB"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(args.output)
    print(f"Augmented synthetic DB created at {args.output}")