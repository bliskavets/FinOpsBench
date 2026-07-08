import argparse
import sqlite3
import random
from pathlib import Path

"""
Augmented synthetic-database generator for the Entergy–Louisiana scenario.

Compared to the initial (simple) DB, the augmented version introduces a more
normalized schema and a large amount of irrelevant, yet realistic looking,
noise data.  This schema forces an agent to perform several hops:
    1. Resolve the company-id by name.
    2. Resolve a metric-id by human label (e.g. "net_revenue").
    3. Look-up the metric value for <company, year, metric>.
    4. Fetch the direction (increase / decrease) for the net-income change.

The answer to the evaluation question still derives exclusively from the
records inserted for company = "Entergy Louisiana" (cid=1).  All other content
is distractor data.
"""

#######################################################################
# Schema helpers                                                      #
#######################################################################

COMPANY_ROWS = [
    (1, "Entergy Louisiana"),  # <- the company relevant to the question
    (2, "PowerGen Midwest"),    # noise company
    (3, "Solaris Energy Corp"),# noise company
]

# The universe of possible financial metrics.  Only two of them are needed for
# the target computation; the rest are purely distractors.
METRIC_ROWS = [
    (1, "net_revenue"),            # required
    (2, "net_income_change_abs"),  # required (absolute value, millions USD)
    (3, "total_assets"),           # noise
    (4, "opex"),                   # noise
    (5, "capex"),                  # noise
]

#######################################################################
# DB construction                                                     #
#######################################################################

def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Companies master table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id  INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL
        );
        """
    )

    # Financial-metrics dictionary
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            metric_id   INTEGER PRIMARY KEY,
            label       TEXT UNIQUE NOT NULL  -- e.g. "net_revenue"
        );
        """
    )

    # Yearly numerical facts (value stored in millions USD)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_facts (
            company_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            metric_id   INTEGER NOT NULL,
            value       REAL    NOT NULL,
            PRIMARY KEY (company_id, year, metric_id),
            FOREIGN KEY (company_id) REFERENCES companies(company_id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(metric_id)
        );
        """
    )

    # Separate table holding textual direction of net-income change
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS income_change_direction (
            company_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            direction   TEXT    NOT NULL CHECK(direction IN ('increase','decrease')),
            PRIMARY KEY (company_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )

    conn.commit()

#######################################################################
# Data population helpers                                             #
#######################################################################

def _insert_reference_company_data(cur: sqlite3.Cursor):
    """Insert the *ground-truth* facts needed to compute the answer."""
    # company_id = 1 (Entergy Louisiana)
    cid = 1

    # Metric ids look-up
    net_rev_id = 1
    ni_change_id = 2

    # --- Year 2011: values taken from the scenario text ----------------
    cur.execute(
        "INSERT OR REPLACE INTO financial_facts VALUES (?,?,?,?);",
        (cid, 2011, net_rev_id, 886.2),  # net revenue 2011
    )
    cur.execute(
        "INSERT OR REPLACE INTO financial_facts VALUES (?,?,?,?);",
        (cid, 2011, ni_change_id, 242.5),  # absolute change in net income
    )
    cur.execute(
        "INSERT OR REPLACE INTO income_change_direction VALUES (?,?,?);",
        (cid, 2011, "increase"),
    )

    # Insert some other years for realism
    for yr, rev, ni_abs, ni_dir in [
        (2010, 1043.7, 1.4,  "decrease"),
        (2012, 915.8,  35.1, "increase"),
    ]:
        cur.execute(
            "INSERT OR REPLACE INTO financial_facts VALUES (?,?,?,?);",
            (cid, yr, net_rev_id, rev),
        )
        cur.execute(
            "INSERT OR REPLACE INTO financial_facts VALUES (?,?,?,?);",
            (cid, yr, ni_change_id, ni_abs),
        )
        cur.execute(
            "INSERT OR REPLACE INTO income_change_direction VALUES (?,?,?);",
            (cid, yr, ni_dir),
        )


def _insert_noise_data(cur: sqlite3.Cursor):
    """Populate the DB with distractor rows for other companies/metrics."""
    years = [2009, 2010, 2011, 2012, 2013]
    metric_ids = [row[0] for row in METRIC_ROWS]

    for cid in (2, 3):  # noise companies
        for year in years:
            for mid in metric_ids:
                # Skip a handful of entries at random so that the table is not fully dense
                if random.random() < 0.15:
                    continue
                val = round(random.uniform(50.0, 1500.0), 2)
                cur.execute(
                    "INSERT OR IGNORE INTO financial_facts VALUES (?,?,?,?);",
                    (cid, year, mid, val),
                )

            # Direction table for noise: random selection
            dir_val = random.choice(["increase", "decrease"])
            cur.execute(
                "INSERT OR REPLACE INTO income_change_direction VALUES (?,?,?);",
                (cid, year, dir_val),
            )

#######################################################################
# Main entry-point                                                    #
#######################################################################

def populate_seed_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert dictionary tables first
    cur.executemany(
        "INSERT OR REPLACE INTO companies VALUES (?,?);",
        COMPANY_ROWS,
    )
    cur.executemany(
        "INSERT OR REPLACE INTO metrics VALUES (?,?);",
        METRIC_ROWS,
    )

    # Insert core and noise data
    _insert_reference_company_data(cur)
    _insert_noise_data(cur)

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (overwritten if exists)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh on each invocation

    with sqlite3.connect(db_path) as conn:
        build_schema(conn)
        populate_seed_data(conn)

    print(f"Augmented synthetic finance DB created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
