import argparse
import os
import random
import sqlite3
from pathlib import Path


###############################################################################
# synthetic_db_generator_augmented.py                                         #
# --------------------------------------------------------------------------- #
# A more sophisticated (and intentionally noisy) synthetic finance database   #
# that mirrors a real-world warehouse where multiple risk metrics are stored  #
# in a dimensional schema.                                                    #
###############################################################################
# Design choices                                                             #
# 1. Star-schema-like separation between a *metric_types* dimension table     #
#    and a fact table *credit_curve_impacts* that stores sensitivities for    #
#    various parallel credit-curve shifts (in basis points).                  #
# 2. Multiple metrics, years and shift magnitudes are inserted so that the    #
#    agent must locate the correct slice (metric="DVA Sensitivity",          #
#    shift_bp=1) before it can read the pertinent 2009/2010 values.          #
###############################################################################


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _reset_db(db_path: str) -> None:
    """Delete any existing DB so that reruns start from a clean slate."""
    path = Path(db_path)
    if path.exists():
        path.unlink()


def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create the dimensional schema needed for the exercise."""

    cur.execute(
        """
        CREATE TABLE metric_types (
            id           INTEGER PRIMARY KEY,
            name         TEXT UNIQUE NOT NULL,
            description  TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE credit_curve_impacts (
            year      INTEGER NOT NULL,
            shift_bp  INTEGER NOT NULL,  -- the magnitude of the parallel shift
            metric_id INTEGER NOT NULL REFERENCES metric_types(id),
            amount    REAL    NOT NULL, -- impact expressed in millions USD
            PRIMARY KEY (year, shift_bp, metric_id)
        );
        """
    )


def _seed_metric_types(cur: sqlite3.Cursor) -> None:
    """Populate the *metric_types* dimension with one relevant and
    several irrelevant (distractor) entries.
    """
    metrics = [
        (1, "DVA Sensitivity", "Debit Valuation Adjustment sensitivity to a parallel credit-spread shift"),
        (2, "CVA Sensitivity", "Credit Valuation Adjustment sensitivity (distractor)"),
        (3, "VaR Diversification Benefit", "Value-at-Risk diversification benefit (distractor)")
    ]
    cur.executemany("INSERT INTO metric_types VALUES (?, ?, ?);", metrics)


def _seed_credit_curve_impacts(cur: sqlite3.Cursor) -> None:
    """Insert fact rows for multiple metrics, years and shift magnitudes."""

    # -----------------------------
    # Relevant rows (metric_id = 1)
    # -----------------------------
    relevant_rows = [
        # year, shift_bp, metric_id, amount (millions)
        (2009, 1, 1, 39.0),
        (2010, 1, 1, 35.0),
    ]

    # Optional additional years for DVA to increase noise
    noise_years = [2008, 2011, 2012]
    for y in noise_years:
        amt = round(random.uniform(30, 45), 2)
        relevant_rows.append((y, 1, 1, amt))

    # Add DVA sensitivity for other shift magnitudes (5bp, 10bp) as distractors
    for y in (2009, 2010):
        relevant_rows.append((y, 5, 1, round(random.uniform(150, 220), 2)))
        relevant_rows.append((y, 10, 1, round(random.uniform(300, 420), 2)))

    # ----------------------------------
    # Completely irrelevant metric rows
    # ----------------------------------
    distractor_rows = []
    for metric_id in (2, 3):
        for y in range(2008, 2013):
            for shift in (1, 5, 10):
                amount = round(random.uniform(10, 500), 2)
                distractor_rows.append((y, shift, metric_id, amount))

    # Insert all rows
    cur.executemany(
        """
        INSERT INTO credit_curve_impacts (year, shift_bp, metric_id, amount)
        VALUES (?, ?, ?, ?);
        """,
        relevant_rows + distractor_rows,
    )


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str) -> None:
    """Create and populate an augmented SQLite database."""
    _reset_db(db_path)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        _create_schema(cur)
        _seed_metric_types(cur)
        _seed_credit_curve_impacts(cur)

        conn.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database for tool-use evaluation."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists (helpful when called from other working dirs)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    create_augmented_db(args.output)

    print(f"Augmented synthetic database created at: {args.output}")
