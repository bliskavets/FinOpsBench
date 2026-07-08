import argparse
import sqlite3
import os
from typing import List, Tuple


################################################################################
# Synthetic DB (augmented) generator                                           #
#                                                                              #
# The goal of this version is to add more structure and a few distracting      #
# entities around the core information that is still required to answer the    #
# question "what portion of total cash obligations is due within the next 12   #
# months?".  The data needed for the correct answer are still present, but     #
# they live inside a slightly more elaborate schema.                           #
################################################################################


# --------------------------------------------------------------------------- #
# Helper functions                                                             #
# --------------------------------------------------------------------------- #

def _ensure_dir_exists(db_path: str):
    """Create parent directories for the DB file if they don't exist."""
    dir_name = os.path.dirname(os.path.abspath(db_path))
    if dir_name:
        os.makedirs(dir_name, exist_ok=True)


# --------------------------------------------------------------------------- #
# Core generator                                                               #
# --------------------------------------------------------------------------- #

def create_augmented_database(db_path: str):
    """Create an SQLite database that contains the (augmented) maturity
    schedule as well as several extra tables meant to increase the search
    space for an autonomous agent.
    """
    _ensure_dir_exists(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    #-------------------------------------------------------------------------
    # DROP any existing objects so the generator is idempotent.
    #-------------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS cash_obligations;
        DROP TABLE IF EXISTS maturity_buckets;
        DROP TABLE IF EXISTS summary_totals;

        /* Distraction tables */
        DROP TABLE IF EXISTS interest_rates;
        DROP TABLE IF EXISTS subsidiary_buckets;
        DROP TABLE IF EXISTS subsidiary_cash_obligations;
        """
    )

    #-------------------------------------------------------------------------
    # Main tables holding the information we truly need                       
    #-------------------------------------------------------------------------

    # Each bucket represents a calendar year (or the catch-all "thereafter").
    cur.execute(
        """
        CREATE TABLE maturity_buckets (
            bucket_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            label          TEXT    NOT NULL UNIQUE,    -- e.g. "2011", "thereafter"
            start_year     INTEGER,                    -- numeric year if applicable
            end_year       INTEGER                     -- numeric year if applicable
        );
        """
    )

    # For each bucket we break obligations by type (adds an extra hop).
    cur.execute(
        """
        CREATE TABLE cash_obligations (
            bucket_id          INTEGER NOT NULL,
            obligation_type    TEXT    NOT NULL,       -- e.g. "principal", "interest", "fees"
            amount_thousands   INTEGER NOT NULL,
            FOREIGN KEY(bucket_id) REFERENCES maturity_buckets(bucket_id)
        );
        """
    )

    # A summary table with totals by obligation_type (more noise).
    cur.execute(
        """
        CREATE TABLE summary_totals (
            summary_id         INTEGER PRIMARY KEY CHECK (summary_id = 1),
            obligation_type    TEXT    NOT NULL,
            total_thousands    INTEGER NOT NULL
        );
        """
    )

    #-------------------------------------------------------------------------
    # Insert the REAL maturity schedule (principal amounts only)              
    #-------------------------------------------------------------------------

    # (figures are already in thousands)
    principal_schedule: List[Tuple[str, int]] = [
        ("2011",  74_896),
        ("2012", 625_884),
        ("2013",     618),
        ("2014",1_750_479),
        ("2015", 600_489),
        ("thereafter", 2_541_858),
    ]

    # Map label -> bucket_id so we can insert into cash_obligations
    bucket_id_map = {}

    for label, _ in principal_schedule:
        try:
            yr = int(label)
            start_year = end_year = yr
        except ValueError:
            # "thereafter" bucket: arbitrarily choose a range that starts after 2015
            start_year = 2016
            end_year   = None

        cur.execute(
            "INSERT INTO maturity_buckets (label, start_year, end_year) VALUES (?,?,?);",
            (label, start_year, end_year),
        )
        bucket_id = cur.lastrowid
        bucket_id_map[label] = bucket_id

    # Insert principal amounts
    for label, amount in principal_schedule:
        cur.execute(
            "INSERT INTO cash_obligations (bucket_id, obligation_type, amount_thousands) VALUES (?,?,?);",
            (bucket_id_map[label], "principal", amount),
        )

    #-------------------------------------------------------------------------
    # Insert EXTRA (distracting) obligation rows                              
    #-------------------------------------------------------------------------

    import random
    random.seed(42)

    for label in bucket_id_map.keys():
        # add a bogus "interest" figure ranging from 1k to 25k
        cur.execute(
            "INSERT INTO cash_obligations (bucket_id, obligation_type, amount_thousands) VALUES (?,?,?);",
            (
                bucket_id_map[label],
                "interest",
                random.randint(1_000, 25_000),
            ),
        )

        # add a bogus "fees" figure ranging from 100 to 5k
        cur.execute(
            "INSERT INTO cash_obligations (bucket_id, obligation_type, amount_thousands) VALUES (?,?,?);",
            (
                bucket_id_map[label],
                "fees",
                random.randint(100, 5_000),
            ),
        )

    #-------------------------------------------------------------------------
    # Compute and insert summary totals                                        
    #-------------------------------------------------------------------------
    principal_total = sum(amount for _label, amount in principal_schedule)
    # Store only the principal total – agents will have to pick the right one.
    cur.execute(
        "INSERT INTO summary_totals (summary_id, obligation_type, total_thousands) VALUES (1, ?, ?);",
        ("principal", principal_total),
    )

    #-------------------------------------------------------------------------
    # Distraction tables (never used in correct plan)                          
    #-------------------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE interest_rates (
            rate_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            rate_pct    REAL    NOT NULL
        );
        """
    )
    # populate a few rows of irrelevant data
    for yr in range(2010, 2016):
        cur.execute(
            "INSERT INTO interest_rates (year, rate_pct) VALUES (?, ?);",
            (yr, round(random.uniform(2.0, 9.0), 2)),
        )

    # A subsidiary schedule – looks similar but totally irrelevant
    cur.executescript(
        """
        CREATE TABLE subsidiary_buckets (
            sub_bucket_id INTEGER PRIMARY KEY AUTOINCREMENT,
            label         TEXT UNIQUE,
            subsidiary    TEXT NOT NULL
        );

        CREATE TABLE subsidiary_cash_obligations (
            sub_bucket_id     INTEGER,
            obligation_type   TEXT,
            amount_thousands  INTEGER,
            FOREIGN KEY(sub_bucket_id) REFERENCES subsidiary_buckets(sub_bucket_id)
        );
        """
    )

    # Insert some fake subsidiary data
    subsidiary_labels = ["2011", "2012", "2013", "thereafter"]
    for lbl in subsidiary_labels:
        cur.execute(
            "INSERT INTO subsidiary_buckets (label, subsidiary) VALUES (?, 'TowerCo Intl');",
            (lbl,),
        )
        sub_id = cur.lastrowid
        cur.execute(
            "INSERT INTO subsidiary_cash_obligations (sub_bucket_id, obligation_type, amount_thousands) VALUES (?,?,?);",
            (sub_id, "principal", random.randint(10_000, 100_000)),
        )

    # Commit all changes and close the connection
    conn.commit()
    conn.close()


# --------------------------------------------------------------------------- #
# Command-line interface                                                      #
# --------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
