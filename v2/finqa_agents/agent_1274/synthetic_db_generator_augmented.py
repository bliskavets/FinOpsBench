import argparse
import sqlite3
import os
import random
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Helper utilities for deterministic data creation
# -----------------------------------------------------------------------------

RND = random.Random(42)  # Fixed seed for reproducibility


def _generate_metric_rows(years: List[int]) -> List[Tuple[int, str, float]]:
    """Create rows in the form (year, metric_name, amount).

    The function populates *both* the metrics required to answer the
    question (``net_cash_from_operations`` and ``additions_to_properties``)
    as well as a handful of distracting metrics (e.g., ``total_debt``).
    """
    rows = []

    for yr in years:
        # --------------------------------------------------------------
        # Primary metrics (figures in millions of USD)
        # --------------------------------------------------------------
        if yr == 2013:
            net_ops = 1807.0
            prop_add = 637.0  # NOTE: stored as a positive number
        elif yr == 2012:
            net_ops = 1758.0
            prop_add = 533.0
        elif yr == 2011:
            net_ops = 1595.0
            prop_add = 594.0
        else:
            # Synthetic / distractor years – generate plausible numbers
            net_ops = float(RND.randint(1400, 2600))
            prop_add = float(RND.randint(400, 900))

        rows.append((yr, "net_cash_from_operations", net_ops))
        rows.append((yr, "additions_to_properties", prop_add))

        # --------------------------------------------------------------
        # Distraction metrics — unrelated to the final answer
        # --------------------------------------------------------------
        total_debt = float(RND.randint(5000, 9000))
        capex = float(RND.randint(350, 950))
        rows.append((yr, "total_debt", total_debt))
        rows.append((yr, "capital_expenditures", capex))

    return rows


def create_augmented_database(db_path: str):
    """Create a *richer* SQLite database designed to make the reasoning path
    longer (multi-hop) while still preserving the information required to
    compute the 2013 cash-flow retention percentage.
    """

    # Remove any stale artefact from a previous run so everything stays idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema design
    # ------------------------------------------------------------------
    # 1. "years" — catalogue of fiscal years we have data for.
    # 2. "cash_metrics" — *de-normalised* key/value store holding various
    #    financial amounts (both relevant & irrelevant to the task).
    # ------------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE years (
            year INTEGER PRIMARY KEY
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE cash_metrics (
            year   INTEGER NOT NULL,
            metric TEXT    NOT NULL,
            amount REAL    NOT NULL,
            PRIMARY KEY (year, metric),
            FOREIGN KEY (year) REFERENCES years(year)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate the tables
    # ------------------------------------------------------------------
    years = list(range(2010, 2016))  # 2010-2015 inclusive
    cur.executemany("INSERT INTO years(year) VALUES (?)", [(y,) for y in years])

    metric_rows = _generate_metric_rows(years)
    cur.executemany("INSERT INTO cash_metrics VALUES (?, ?, ?)", metric_rows)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB for multi-hop tool use.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path for the SQLite database (default: synthetic_finance.db)",
    )

    args = parser.parse_args()
    create_augmented_database(args.output)
