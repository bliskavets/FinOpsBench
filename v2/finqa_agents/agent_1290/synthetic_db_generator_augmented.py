import argparse
import os
import sqlite3

"""Synthetic database generator – AUGMENTED VERSION.

This script builds a more elaborate sqlite database that represents the debt
maturity schedule scattered across several instruments instead of a single row
per bucket.  The objective remains the same (compute what % of total
outstanding principal matures after 2011) but the data required to arrive at
that answer is now buried one level deeper.

Schema overview
---------------
1. instruments
   id INTEGER PRIMARY KEY
   name TEXT – human-readable instrument identifier
   type TEXT – category (e.g. "mortgage", "senior note")

2. maturities
   id INTEGER PRIMARY KEY
   instrument_id INTEGER REFERENCES instruments(id)
   year_bucket TEXT  – same labels as in the 10-K ("2007", …, "thereafter")
   amount_thousands INTEGER NOT NULL – principal due in that bucket

3. aggregates
   metric TEXT PRIMARY KEY
   amount_thousands INTEGER NOT NULL – cached high-level numbers quoted in the filing

Data logic
----------
• The six year buckets from the disclosure (2007-2011 & "thereafter") are
  represented, but each bucket value is split across five different
  instruments.  The sum across instruments for each bucket matches the
  disclosure exactly, so the correct answer (54.0%) is preserved.
• A handful of *distractor* rows are injected (e.g. additional instruments with
  zero balances or small immaterial balances in other future buckets) to make
  naïve aggregation paths more brittle.

Running the script will (re-)generate the database at the user-supplied path
(`synthetic_finance.db` by default).
"""

# ---------------------------------------------------------------------------
# Hard-coded synthetic data – deterministic for reproducibility
# ---------------------------------------------------------------------------
INSTRUMENTS = [
    (1, "Senior Notes – Series A", "senior_note"),
    (2, "Mortgage Loan Pool X", "mortgage"),
    (3, "Term Loan Facility", "term_loan"),
    (4, "Senior Notes – Series B", "senior_note"),
    (5, "CMBS 2010-1", "mortgage"),
]

# Helper to quickly build the maturity rows
def _maturity_row(instrument_id: int, bucket: str, amount: int):
    # id will be autoincremented, so None placeholder
    return (instrument_id, bucket, amount)

# Amounts per bucket are apportioned across the five instruments such that the
# bucket totals reconcile to the disclosure numbers (all figures in thousands).
MATURITY_SPLITS = {
    "2007":   [20_000, 30_206, 10_000, 35_000, 35_000],
    "2008":   [ 5_000,  4_117,  4_000, 10_000, 10_000],
    "2009":   [50_000, 70_000,100_000, 80_725, 72_000],
    "2010":   [50_000, 60_000, 40_000, 55_915, 60_000],
    "2011":   [60_000, 50_000, 55_000, 48_761, 60_000],
    "thereafter": [300_000, 250_000, 200_000, 311_265, 200_000],
}

# Sanity check while building the script – disabled in production
_expected_totals = {
    "2007": 130_206,
    "2008":  33_117,
    "2009": 372_725,
    "2010": 265_915,
    "2011": 273_761,
    "thereafter": 1_261_265,
}
for bucket, splits in MATURITY_SPLITS.items():
    assert sum(splits) == _expected_totals[bucket], f"Bucket {bucket} does not sum correctly"

total_maturities_disclosed = 2_336_989  # matches the filing

# A couple of irrelevant future buckets to mislead an agent if it aggregates naively
DISTRACTOR_BUCKETS = [
    _maturity_row(1, "2012", 5_000),
    _maturity_row(3, "2015", 12_000),
    _maturity_row(4, "2020", 25_000),
]


# ---------------------------------------------------------------------------
# Build DB
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    # Start fresh each time for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # -----------------  create schema  -----------------
    cur.execute(
        """
        CREATE TABLE instruments (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE maturities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_id INTEGER NOT NULL REFERENCES instruments(id),
            year_bucket TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE aggregates (
            metric TEXT PRIMARY KEY,
            amount_thousands INTEGER NOT NULL
        );
        """
    )

    # -----------------  populate data  -----------------
    cur.executemany("INSERT INTO instruments(id, name, type) VALUES(?, ?, ?);", INSTRUMENTS)

    maturity_rows = []
    for bucket, splits in MATURITY_SPLITS.items():
        for idx, amount in enumerate(splits):
            instrument_id = INSTRUMENTS[idx][0]  # id is first element
            maturity_rows.append(_maturity_row(instrument_id, bucket, amount))

    # Add distractor rows
    maturity_rows.extend(DISTRACTOR_BUCKETS)

    cur.executemany(
        "INSERT INTO maturities(instrument_id, year_bucket, amount_thousands) VALUES(?, ?, ?);",
        maturity_rows,
    )

    # populate aggregates table with the disclosed total and a few red herrings
    aggregates_data = [
        ("total_maturities", total_maturities_disclosed),
        ("weighted_avg_interest_rate", 7_06),   # dummy value just to pad the table
        ("total_distractor_debt", 42_000),      # unrelated
    ]
    cur.executemany("INSERT INTO aggregates VALUES(?, ?);", aggregates_data)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be generated",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()