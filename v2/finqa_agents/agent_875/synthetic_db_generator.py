import argparse
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator (step 2)
------------------------------------
This script builds a minimal SQLite database that mirrors the equity-compensation
plan disclosure table appearing in the scenario description.  Only the facts that
are strictly necessary to calculate the total cash proceeds if every outstanding
option were exercised are stored.

Schema
~~~~~~
Table: equity_compensation_plans
    id                  INTEGER PRIMARY KEY AUTOINCREMENT
    category            TEXT                    -- description of the plan bucket
    outstanding_shares  INTEGER NOT NULL        -- column (a) in the disclosure
    weighted_avg_price  REAL    NOT NULL        -- column (b)
    remaining_available INTEGER NOT NULL        -- column (c)

Rows inserted (as of 31-Dec-2003):
    1. equity compensation plans approved by security holders
    2. equity compensation plans not approved by security holders (1)
    3. total (aggregated row that appears at bottom of the table)

The aggregated row is added so that downstream reasoning can either use the
pre-computed total line *or* compute it by summing the granular rows.  Both paths
lead to the same correct answer.
"""

def build_db(path: Path) -> None:
    """Create the SQLite database and populate it with synthetic data."""

    # Ensure parent directory exists
    path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Drop table if it already exists (idempotency)
    cur.execute("DROP TABLE IF EXISTS equity_compensation_plans;")

    # Create schema
    cur.execute(
        """
        CREATE TABLE equity_compensation_plans (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            category            TEXT    NOT NULL,
            outstanding_shares  INTEGER NOT NULL,
            weighted_avg_price  REAL    NOT NULL,
            remaining_available INTEGER NOT NULL
        );
        """
    )

    # Insert the two actual plan buckets
    plans = [
        (
            "equity compensation plans approved by security holders",
            29_061_549,  # outstanding shares
            13.80,       # weighted-average exercise price ($)
            16_720_238,  # shares still available for future grants
        ),
        (
            "equity compensation plans not approved by security holders (1)",
            11_754_222,
            13.09,
            225_609,
        ),
    ]

    cur.executemany(
        """
        INSERT INTO equity_compensation_plans
            (category, outstanding_shares, weighted_avg_price, remaining_available)
        VALUES (?, ?, ?, ?);
        """,
        plans,
    )

    # Insert the aggregated "total" row exactly as it appears in the disclosure.
    # Although this can be derived on the fly, providing it here allows for an
    # alternative (shortcut) reasoning path.
    cur.execute(
        """
        INSERT INTO equity_compensation_plans
            (category, outstanding_shares, weighted_avg_price, remaining_available)
        VALUES (?, ?, ?, ?);
        """,
        (
            "total",
            40_815_771,  # column (a) total
            13.59,       # weighted-average exercise price for the total bucket
            16_945_847,  # column (c) total
        ),
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be saved.",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
