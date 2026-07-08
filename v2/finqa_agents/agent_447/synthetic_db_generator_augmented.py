import argparse
import sqlite3
from pathlib import Path
import random

"""
Augmented synthetic-database generator
-------------------------------------
This script builds a *richer* SQLite schema than the minimal generator.
The goal is to make the reasoning path longer (multi-hop) and to add a
healthy amount of potentially distracting information while still
retaining the data needed to answer the question:
    "What was the percent of avg exposure on the 2017 derivative receivables?"

Schema (overview)
=================
1. categories
      id (PK) | name                – e.g. "credit-risk", "liquidity"
2. metrics
      id (PK) | category_id | name | description
3. metric_values
      metric_id | year | amount_billion  (PK is the whole row)

Only two *critical* metrics are required to answer the question, but we
also add a handful of irrelevant/distractor metrics to increase the
complexity of the search space.
"""

# ---------------------------------------------------------------------------
# Helper data that will be inserted
# ---------------------------------------------------------------------------
CATEGORY_ROWS = [
    (1, "credit-risk"),
    (2, "market-risk"),
    (3, "liquidity"),
]

# key –> (metric_id, category_id, metric_name, description)
METRIC_DEFINITIONS = {
    "avg_exposure_three_year": (
        101,
        1,
        "avg_exposure_three_year",
        "Three-year average exposure used for pricing / CVA calculations.",
    ),
    "derivative_receivables_net_all_collateral": (
        102,
        1,
        "derivative_receivables_net_all_collateral",
        "Derivative receivables after netting and all collateral.",
    ),
    # Distractor metrics -----------------------------------------------------
    "peak_exposure": (
        103,
        1,
        "peak_exposure",
        "Peak potential exposure at 97.5 % confidence.",
    ),
    "dre": (
        104,
        1,
        "derivative_risk_equivalent",
        "Derivative Risk Equivalent (DRE) exposure.",
    ),
    "total_net_cash_collateral": (
        105,
        3,
        "total_net_cash_collateral",
        "Total net of cash collateral posted against derivatives.",
    ),
}

# metric_id -> {year: amount}
CRITICAL_VALUES = {
    101: {2016: 31.1, 2017: 29.0},  # avg exposure 3-yr
    102: {2016: 41.4, 2017: 40.4},  # receivables net of collateral
}

# Distractor numeric values (fabricated & randomised for several years)
RANDOM_YEARS = [2015, 2016, 2017, 2018, 2019]

def build_db(path: Path):
    if path.exists():
        path.unlink()  # rebuild from scratch for idempotency

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema creation
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE categories (
            id          INTEGER PRIMARY KEY,
            name        TEXT NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            id          INTEGER PRIMARY KEY,
            category_id INTEGER NOT NULL REFERENCES categories(id),
            name        TEXT NOT NULL UNIQUE,
            description TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE metric_values (
            metric_id       INTEGER NOT NULL REFERENCES metrics(id),
            year            INTEGER NOT NULL,
            amount_billion  REAL    NOT NULL,
            PRIMARY KEY (metric_id, year)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate categories & metrics
    # ------------------------------------------------------------------
    cur.executemany("INSERT INTO categories(id, name) VALUES (?, ?)", CATEGORY_ROWS)

    metric_rows = [val for val in METRIC_DEFINITIONS.values()]
    cur.executemany(
        "INSERT INTO metrics(id, category_id, name, description) VALUES (?, ?, ?, ?)",
        metric_rows,
    )

    # ------------------------------------------------------------------
    # Insert metric values – critical + distractors
    # ------------------------------------------------------------------
    metric_value_rows = []

    # Critical numbers (deterministic so tests are reproducible)
    for metric_id, year_values in CRITICAL_VALUES.items():
        for year, amount in year_values.items():
            metric_value_rows.append((metric_id, year, amount))

    # Generate random distractor numbers for all metrics, all years
    rng = random.Random(42)  # fixed seed for reproducibility
    for metric_id in METRIC_DEFINITIONS.keys():
        # Skip if values already exist (avoid duplicates for critical rows)
        metric_pk = METRIC_DEFINITIONS[metric_id][0]
        for yr in RANDOM_YEARS:
            if metric_pk in CRITICAL_VALUES and yr in CRITICAL_VALUES[metric_pk]:
                continue  # already inserted
            fake_amount = round(rng.uniform(10.0, 60.0), 1)
            metric_value_rows.append((metric_pk, yr, fake_amount))

    cur.executemany(
        "INSERT INTO metric_values(metric_id, year, amount_billion) VALUES (?, ?, ?)",
        metric_value_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI plumbing
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the augmented SQLite DB.",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    if output_path.parent.exists() is False:
        output_path.parent.mkdir(parents=True, exist_ok=True)

    build_db(output_path)


if __name__ == "__main__":
    main()
