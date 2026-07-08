import sqlite3
import argparse
import random

""" 
Augmented synthetic database generator (Step 5)
------------------------------------------------
This script creates a richer, more complex SQLite database compared to the
minimal version produced in *synthetic_db_generator.py*.  The new schema
introduces multi-segment figures, extra metrics and several decoy years so
that answering the original question (total interest income for 2011+2012)
requires a multi-hop aggregation instead of a single direct lookup.

Key tables
~~~~~~~~~~
1. segment_interest_income  – Interest-income amounts split by business
   segment (Consumer, Enterprise, Other) and year.
2. segment_metrics          – Additional per-segment metrics such as
   interest_expense or fee_income (irrelevant to the target question but
   useful as distractors).
3. other_financial_metrics  – Company-level yearly metrics unrelated to the
   task (extra noise).

For 2011 and 2012 the interest-income values are split so that their sums are
exactly 37.8 and 29.5 respectively (both expressed in millions).  Random
numbers are generated for the remaining years and metrics to make the DB look
realistic and enlarge the search space for an agent.
"""

# ---------------------------------------------------------------------------
#                           DB CONSTRUCTION LOGIC
# ---------------------------------------------------------------------------

def create_augmented_db(path: str) -> None:
    """Create the augmented SQLite database at *path*.  If the file already
    exists it will be overwritten (tables are dropped and recreated)."""

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Ensure idempotency: drop the tables if they already exist
    cur.execute("DROP TABLE IF EXISTS segment_interest_income")
    cur.execute("DROP TABLE IF EXISTS segment_metrics")
    cur.execute("DROP TABLE IF EXISTS other_financial_metrics")

    # 1. Core table – interest income split by segment
    cur.execute(
        """
        CREATE TABLE segment_interest_income (
            year    INTEGER,
            segment TEXT,
            amount  REAL,
            PRIMARY KEY (year, segment)
        )
        """
    )

    # 2. Extra per-segment metrics (decoys)
    cur.execute(
        """
        CREATE TABLE segment_metrics (
            year    INTEGER,
            segment TEXT,
            metric  TEXT,
            amount  REAL,
            PRIMARY KEY (year, segment, metric)
        )
        """
    )

    # 3. Company-level metrics (more noise)
    cur.execute(
        """
        CREATE TABLE other_financial_metrics (
            year   INTEGER,
            metric TEXT,
            amount REAL,
            PRIMARY KEY (year, metric)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate the key table with *true* data for 2011 & 2012 plus decoys
    # ------------------------------------------------------------------
    interest_rows = [
        # True rows – the ones needed to answer the question
        (2011, "Consumer",   20.0),
        (2011, "Enterprise", 15.0),
        (2011, "Other",       2.8),   # 20.0 + 15.0 + 2.8 = 37.8

        (2012, "Consumer",   12.0),
        (2012, "Enterprise", 14.5),
        (2012, "Other",       3.0),   # 12.0 + 14.5 + 3.0 = 29.5
    ]

    # Add random (irrelevant) rows for additional years to increase noise
    extra_years = [2010, 2013, 2014]
    segments = ["Consumer", "Enterprise", "Other"]
    for yr in extra_years:
        for seg in segments:
            rnd_amount = round(random.uniform(10.0, 40.0), 1)
            interest_rows.append((yr, seg, rnd_amount))

    cur.executemany(
        "INSERT INTO segment_interest_income(year, segment, amount) VALUES (?,?,?)",
        interest_rows,
    )

    # ------------------------------------------------------------------
    # Populate the decoy tables (segment_metrics & other_financial_metrics)
    # ------------------------------------------------------------------

    segment_metrics_rows = []
    for yr in range(2010, 2015):
        for seg in segments:
            # Completely unrelated metrics
            segment_metrics_rows.append((yr, seg, "interest_expense", round(random.uniform(5, 25), 1)))
            segment_metrics_rows.append((yr, seg, "fee_income",        round(random.uniform(3, 15), 1)))
    cur.executemany(
        "INSERT INTO segment_metrics(year, segment, metric, amount) VALUES (?,?,?,?)",
        segment_metrics_rows,
    )

    other_metrics_rows = []
    for yr in range(2010, 2015):
        other_metrics_rows.append((yr, "operating_income", round(random.uniform(100, 500), 1)))
        other_metrics_rows.append((yr, "net_income",       round(random.uniform(50,  300), 1)))
    cur.executemany(
        "INSERT INTO other_financial_metrics(year, metric, amount) VALUES (?,?,?)",
        other_metrics_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
#                                   MAIN
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
