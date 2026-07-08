import argparse
import sqlite3
import os
import random
from typing import List, Tuple


###############################################################################
# Helper data – raw numbers for 2014 that we know are needed to answer the
# question.  We also synthesise some fake data for other years / segments so
# that the DB looks richer and is therefore harder to navigate.
###############################################################################

STATE_ROWS_2014: List[Tuple[str, int, float, float]] = [
    # (state_name, customers, population_served_millions, operating_revenue_millions)
    ("New Jersey", 648_066, 2.7, 652.3),
    ("Pennsylvania", 666_415, 2.2, 605.4),
    ("Missouri", 464_498, 1.5, 270.2),
    ("Illinois", 312_017, 1.3, 262.3),
    ("California", 174_198, 0.6, 209.8),
    ("Indiana", 293_666, 1.2, 200.6),
    ("West Virginia", 170_371, 0.6, 127.0),
    # Break the "Other" bucket into a few arbitrary smaller states so that the
    # agent cannot simply look for a single aggregated row.
    ("Kentucky", 120_000, 0.5, 89.0),
    ("Ohio", 140_000, 0.6, 96.0),
    ("Maryland", 110_000, 0.4, 78.0),
]

# We want the grand‐total to match 3,219,192 customers and 11.9 m population.
TOTAL_CUSTOMERS_2014 = 3_219_192
TOTAL_POP_SERV_M_2014 = 11.9
TOTAL_REVENUE_2014 = 2_674.3  # in millions

###############################################################################
# Database creation helpers
###############################################################################

def create_tables(cur: sqlite3.Cursor):
    """Create all tables needed by the augmented environment."""

    # Base table for states – makes it possible to join via surrogate keys.
    cur.execute("DROP TABLE IF EXISTS states")
    cur.execute(
        """
        CREATE TABLE states (
            state_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            state_name    TEXT UNIQUE NOT NULL
        )
        """
    )

    # Detailed metrics by state & year (regulated segment only).
    cur.execute("DROP TABLE IF EXISTS regulated_state_metrics")
    cur.execute(
        """
        CREATE TABLE regulated_state_metrics (
            year                        INTEGER NOT NULL,
            state_id                    INTEGER NOT NULL,
            customers                   INTEGER NOT NULL,
            population_served_millions  REAL    NOT NULL,
            operating_revenue_millions  REAL    NOT NULL,
            PRIMARY KEY (year, state_id),
            FOREIGN KEY (state_id) REFERENCES states(state_id)
        )
        """
    )

    # Company-level roll-ups by segment and year.  Only one of those rows is
    # actually useful for the task (regulated businesses).  The others are
    # decoys.
    cur.execute("DROP TABLE IF EXISTS company_segment_summary")
    cur.execute(
        """
        CREATE TABLE company_segment_summary (
            year                INTEGER NOT NULL,
            segment_name        TEXT    NOT NULL,
            total_customers     INTEGER,
            total_population_m  REAL,
            total_revenue_m     REAL,
            PRIMARY KEY (year, segment_name)
        )
        """
    )

    # A totally irrelevant table to add noise.
    cur.execute("DROP TABLE IF EXISTS executive_compensation")
    cur.execute(
        """
        CREATE TABLE executive_compensation (
            exec_id     INTEGER PRIMARY KEY,
            name        TEXT,
            year        INTEGER,
            salary_m    REAL,
            bonus_m     REAL
        )
        """
    )


def populate_static_content(cur: sqlite3.Cursor):
    """Insert deterministic rows for the 2014 regulated business segment as
    well as some synthetic noise rows for other segments and years.
    """

    # ------------------------------------------------------------------
    # Insert all states
    # ------------------------------------------------------------------
    state_name_to_id = {}
    for state_name, *_ in STATE_ROWS_2014:
        cur.execute("INSERT INTO states(state_name) VALUES (?)", (state_name,))
        state_id = cur.lastrowid
        state_name_to_id[state_name] = state_id

    # ------------------------------------------------------------------
    # Insert the 2014 detailed rows by state for the regulated segment
    # ------------------------------------------------------------------
    for state_name, customers, pop_m, revenue_m in STATE_ROWS_2014:
        cur.execute(
            """
            INSERT INTO regulated_state_metrics
            VALUES (?,?,?,?,?)
            """,
            (
                2014,
                state_name_to_id[state_name],
                customers,
                pop_m,
                revenue_m,
            ),
        )

    # ------------------------------------------------------------------
    # Insert the company level summary for REGULATED BUSINESSES (the one the
    # agent actually needs).
    # ------------------------------------------------------------------
    cur.execute(
        """
        INSERT INTO company_segment_summary
        VALUES (?,?,?,?,?)
        """,
        (
            2014,
            "regulated_businesses",
            TOTAL_CUSTOMERS_2014,
            TOTAL_POP_SERV_M_2014,
            TOTAL_REVENUE_2014,
        ),
    )

    # ------------------------------------------------------------------
    # Add a few DECOY rows: other segments and other years, with randomised
    # figures so that ratios vary – this will force the agent to identify the
    # right combination of (year, segment).
    # ------------------------------------------------------------------
    random.seed(42)
    segments = ["market_based_operations", "corporate_other"]
    years = [2012, 2013, 2015, 2016]
    for yr in years:
        for seg in segments + ["regulated_businesses"]:
            # Skip the canonical row we already inserted (2014, regulated_businesses)
            if yr == 2014 and seg == "regulated_businesses":
                continue

            cust = random.randint(2_500_000, 3_400_000) if seg == "regulated_businesses" else random.randint(50_000, 150_000)
            pop_m = round(cust / (random.uniform(8.0, 14.0) * 1_000_000) * cust, 1)  # meaningless but looks legit
            rev_m = round(random.uniform(100.0, 3_000.0), 1)
            cur.execute(
                "INSERT INTO company_segment_summary VALUES (?,?,?,?,?)",
                (yr, seg, cust, pop_m, rev_m),
            )

    # ------------------------------------------------------------------
    # Fill the irrelevant executive_compensation table with garbage entries.
    # ------------------------------------------------------------------
    execs = ["Jane Doe", "John Smith", "Alice Johnson", "Bob Lee"]
    exec_id = 1
    for yr in range(2012, 2017):
        for name in execs:
            cur.execute(
                "INSERT INTO executive_compensation VALUES (?,?,?,?,?)",
                (
                    exec_id,
                    name,
                    yr,
                    round(random.uniform(0.3, 3.0), 2),
                    round(random.uniform(0.1, 1.5), 2),
                ),
            )
            exec_id += 1


def create_augmented_database(db_path: str):
    """Create a richer synthetic finance database that still contains the
    information required to answer the customer-penetration question, but also
    a variety of distracting data.
    """
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)
    populate_static_content(cur)

    conn.commit()
    conn.close()


###############################################################################
# Entry-point
###############################################################################

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database for the American Water scenario",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
