import argparse
import sqlite3
import random
from typing import List, Tuple

""" 
Augmented synthetic DB generator for the Kimco Realty option-metrics scenario.

Compared with the minimal database (single table with three rows) this version
introduces:
  • A metrics dimension table holding several metric identifiers.
  • A fact table (option_metrics) storing values for many metrics across a
    broader range of years.
  • Extra, irrelevant records that act as distractors for an agent that tries
    to solve the task without following the correct reasoning chain.

The answer to the evaluation question (growth rate of the weighted-average fair
value of options granted in 2009) is still recoverable through these tables by:
  1. Looking up the metric_id for the desired metric in the metrics table; and
  2. Fetching the 2009 and 2008 values for that metric from option_metrics.
"""

# ------------------------- Helper data & functions ------------------------- #

_METRICS: List[Tuple[str, str]] = [
    ("fair_value", "Weighted-average fair value of options granted"),
    ("risk_free_rate", "Weighted-average risk-free interest rate (%)"),
    ("expected_life", "Weighted-average expected option life (years)"),
    ("volatility", "Weighted-average expected volatility (%)"),
    ("dividend_yield", "Weighted-average expected dividend yield (%)"),
]

# Ground-truth figures for the key metric we care about.
_KEY_METRIC_VALUES = {
    2008: 5.73,
    2009: 3.16,
    2010: 3.82,
}

_RANDOM_YEARS = list(range(2005, 2013))  # 2005-2012 inclusive

# ---------------------------- Schema creation ----------------------------- #

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Dimension table – metric catalogue.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            metric_id TEXT PRIMARY KEY,
            description TEXT NOT NULL
        );
        """
    )

    # Fact table – values of each metric by (year, metric_id).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS option_metrics (
            year INTEGER NOT NULL,
            metric_id TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, metric_id),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )
    conn.commit()

# ---------------------------- Data population ----------------------------- #

def populate_metrics_dim(conn: sqlite3.Connection):
    conn.executemany(
        "INSERT OR IGNORE INTO metrics (metric_id, description) VALUES (?, ?);",
        _METRICS,
    )
    conn.commit()


def _random_float(low: float, high: float) -> float:
    return round(random.uniform(low, high), 2)


def populate_option_metrics(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1) Insert the ground-truth records for the key metric (fair_value).
    for year, val in _KEY_METRIC_VALUES.items():
        cur.execute(
            "INSERT OR REPLACE INTO option_metrics (year, metric_id, value) VALUES (?, ?, ?);",
            (year, "fair_value", val),
        )

    # 2) Insert distractor / filler data for *all* metrics across a wider year range.
    #    The true years already written above will be overwritten with identical values
    #    for metric_id != 'fair_value'.
    for year in _RANDOM_YEARS:
        for metric_id, _ in _METRICS:
            if metric_id == "fair_value" and year in _KEY_METRIC_VALUES:
                # avoid duplicating; already inserted.
                continue
            # choose heuristically sensible ranges so the numbers look plausible
            if metric_id == "fair_value":
                val = _random_float(2.0, 7.0)
            elif metric_id == "risk_free_rate":
                val = _random_float(1.0, 4.0)  # percentage points
            elif metric_id == "expected_life":
                val = _random_float(5.5, 7.0)  # years
            elif metric_id == "volatility":
                val = _random_float(20.0, 60.0)  # percentage points
            elif metric_id == "dividend_yield":
                val = _random_float(3.0, 6.0)  # percentage points
            else:
                val = _random_float(0.0, 10.0)

            cur.execute(
                "INSERT OR IGNORE INTO option_metrics (year, metric_id, value) VALUES (?, ?, ?);",
                (year, metric_id, val),
            )

    conn.commit()

# ------------------------------- Entrypoint ------------------------------- #

def main():
    parser = argparse.ArgumentParser(description="Generate AUGMENTED synthetic finance DB for option metrics.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten",
    )
    args = parser.parse_args()

    # Ensure reproducibility so the filler values are deterministic.
    random.seed(42)

    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_metrics_dim(conn)
        populate_option_metrics(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
