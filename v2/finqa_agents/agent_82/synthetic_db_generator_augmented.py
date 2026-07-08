import argparse
import sqlite3
import os
import random
from typing import List, Tuple

# -----------------------  DATA DEFINITIONS  -----------------------

# Metric definitions that will populate the ``metrics`` reference table.  Each
# metric receives a stable integer ID so that all other tables can refer to it
# without using long text strings over and over again.
METRICS: List[Tuple[int, str, str]] = [
    # (metric_id, metric_code, human_readable_description)
    (1, "pension_expense_including_special_items", "Total pension expense including special items noted below"),
    (2, "settlements_termination_benefits_and_curtailments", "Special items – settlements, termination benefits & curtailments"),
    (3, "weighted_avg_discount_rate_service_cost", "Weighted-average discount rate (service cost)"),
    (4, "weighted_avg_discount_rate_interest_cost", "Weighted-average discount rate (interest cost)"),
    (5, "weighted_avg_expected_return", "Weighted-average expected rate of return on plan assets"),
    (6, "weighted_avg_compensation_increase", "Weighted-average expected rate of compensation increase"),
]

# Key yearly data for the *answer-critical* metric (ID = 1).  We purposefully
# add multiple years – only 2018 and 2019 are relevant for the question, the
# others serve as distractors.
CRITICAL_YEARLY_DATA = {
    2016: 88.4,   # random plausible numbers to create extra rows / noise
    2017: 94.1,
    2018: 91.8,   # <- prior year value that matters
    2019: 27.6,   # <- current year value that matters
    2020: 13.2,
}

# Additional (irrelevant) yearly data for the other metrics.  The generator
# will populate them with semi-random but still plausible figures so that the
# DB looks realistic and – most importantly – *large*.
OTHER_METRIC_YEARS = list(range(2016, 2021))  # 2016-2020 inclusive


def _ensure_fresh_db(path: str):
    """Delete an existing DB file to guarantee idempotent generation."""
    if os.path.exists(path):
        os.remove(path)


# -----------------------  DB CREATION LOGIC  -----------------------

def create_augmented_db(path: str):
    """Create a more elaborate SQLite DB for the augmented environment."""
    _ensure_fresh_db(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # 1) Reference table for all metrics (metric_id is PRIMARY KEY)
    cur.execute(
        """
        CREATE TABLE metrics (
            metric_id   INTEGER PRIMARY KEY,
            metric_code TEXT    UNIQUE NOT NULL,
            description TEXT    NOT NULL
        );
        """
    )

    # 2) Yearly financial values for each metric
    cur.execute(
        """
        CREATE TABLE yearly_financials (
            metric_id INTEGER NOT NULL,
            year      INTEGER NOT NULL,
            value     REAL    NOT NULL,
            PRIMARY KEY (metric_id, year),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )

    # 3) Quarterly breakdown – not required for the answer but increases the
    #    schema complexity.
    cur.execute(
        """
        CREATE TABLE quarterly_financials (
            metric_id INTEGER NOT NULL,
            year      INTEGER NOT NULL,
            quarter   INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            value     REAL    NOT NULL,
            PRIMARY KEY (metric_id, year, quarter),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )

    # 4) A completely irrelevant table to act as a potential distraction.
    cur.execute(
        """
        CREATE TABLE company_metadata (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """
    )

    # -------------------  DATA INSERTION  -------------------

    # Insert all metric definitions
    cur.executemany(
        "INSERT INTO metrics (metric_id, metric_code, description) VALUES (?, ?, ?);",
        METRICS,
    )

    # (A) Insert the critical yearly entries for metric 1
    yearly_rows = [
        (1, yr, val) for yr, val in CRITICAL_YEARLY_DATA.items()
    ]

    # (B) Insert pseudo-random yearly entries for all the other metrics to
    #     create noise.  We keep the numbers in a plausible financial range.
    random.seed(42)
    for metric_id, _, _ in METRICS:
        if metric_id == 1:
            # already added above
            continue
        for year in OTHER_METRIC_YEARS:
            fake_value = round(random.uniform(1.0, 120.0), 1)
            yearly_rows.append((metric_id, year, fake_value))

    cur.executemany(
        "INSERT INTO yearly_financials (metric_id, year, value) VALUES (?, ?, ?);",
        yearly_rows,
    )

    # (C) Populate the quarterly table – for *all* metrics and years – by
    #     simply splitting the yearly value into four equal quarters.  This is
    #     absolutely sufficient for our purposes.
    quarterly_rows: List[Tuple[int, int, int, float]] = []
    for metric_id, year, annual_val in yearly_rows:
        for q in range(1, 5):
            quarterly_rows.append((metric_id, year, q, round(annual_val / 4.0, 2)))

    cur.executemany(
        "INSERT INTO quarterly_financials (metric_id, year, quarter, value) VALUES (?, ?, ?, ?);",
        quarterly_rows,
    )

    # (D) Some random company metadata … fully irrelevant but nice for realism.
    metadata = [
        ("report_currency", "USD"),
        ("fiscal_year_end", "June"),
        ("company_name", "ExampleCorp Holdings"),
    ]
    cur.executemany("INSERT INTO company_metadata (key, value) VALUES (?, ?);", metadata)

    conn.commit()
    conn.close()


# -----------------------  CLI ENTRYPOINT  -----------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB with realistic noise.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic DB successfully generated at: {args.output}")


if __name__ == "__main__":
    main()
