import argparse
import os
import random
import sqlite3
from datetime import datetime

"""Synthetic database generator (augmented version)

This generator creates a markedly richer schema than the simple version used
in step-2 so that the reasoning path for an agent is longer and contains a few
potential "traps" (irrelevant rows and extra ESPP-like programmes).  It still
contains all data that are **required** to compute the total dollar value of
shares issued under the company’s Employee Stock Purchase Plan (ESPP) for the
years 2007-2009.
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def _ensure_parent_dir(path: str):
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)


def _create_tables(cur):
    """Create all tables for the augmented schema."""
    # Drop if they already exist – the script should be idempotent.
    cur.executescript(
        """
        DROP TABLE IF EXISTS espp_programs;
        DROP TABLE IF EXISTS espp_issuances;
        DROP TABLE IF EXISTS espp_prices;
        DROP TABLE IF EXISTS dividend_history;   -- completely irrelevant
        DROP TABLE IF EXISTS stock_splits;       -- irrelevant distraction
        """
    )

    # Master table listing the stock purchase programmes
    cur.execute(
        """
        CREATE TABLE espp_programs (
            program_id      INTEGER PRIMARY KEY,
            program_name    TEXT    NOT NULL UNIQUE,
            inception_year  INTEGER,
            description     TEXT
        );
        """
    )

    # Table storing shares issued (separated from price to force multi-hop)
    cur.execute(
        """
        CREATE TABLE espp_issuances (
            program_id     INTEGER,
            year           INTEGER,
            shares_issued  INTEGER NOT NULL,
            PRIMARY KEY (program_id, year),
            FOREIGN KEY (program_id) REFERENCES espp_programs(program_id)
        );
        """
    )

    # Table storing corresponding weighted-average prices
    cur.execute(
        """
        CREATE TABLE espp_prices (
            program_id          INTEGER,
            year                INTEGER,
            weighted_avg_price  REAL NOT NULL,
            PRIMARY KEY (program_id, year),
            FOREIGN KEY (program_id) REFERENCES espp_programs(program_id)
        );
        """
    )

    # Distraction tables ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE dividend_history (
            year        INTEGER PRIMARY KEY,
            dividend    REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE stock_splits (
            split_date      TEXT PRIMARY KEY,
            split_ratio     REAL,
            description     TEXT
        );
        """
    )


def _insert_programs(cur):
    """Insert three ESPP-like programmes.  Only one of them holds the answers."""
    programmes = [
        (1, "Employee Stock Purchase Plan", 1998, "Quarterly offering to employees (target programme)."),
        (2, "Legacy Stock Purchase Plan", 1990, "Predecessor plan – already terminated."),
        (3, "Executive ESPP",            2005, "Restricted plan for senior executives.")
    ]
    cur.executemany(
        "INSERT INTO espp_programs (program_id, program_name, inception_year, description) VALUES (?, ?, ?, ?);",
        programmes,
    )


def _insert_issuances_and_prices(cur):
    """Populate share counts and prices for all programmes (incl. noise)."""
    random.seed(42)  # for determinism

    # Ground-truth data for the *Employee Stock Purchase Plan* (programme_id 1)
    ground_truth_shares = {
        2007: 20759,
        2008: 36836,
        2009: 65005,
    }
    ground_truth_prices = {
        2007: 37.25,
        2008: 20.97,
        2009: 12.78,
    }

    # Years we are going to fill – a wider window than required
    years = list(range(2005, 2012))

    # Helper to generate random but plausible numbers for noise rows
    def rnd_shares():
        return random.randint(10_000, 80_000)

    def rnd_price():
        return round(random.uniform(10, 40), 2)

    # Insert rows for every year/programme pair
    for year in years:
        for pid in (1, 2, 3):
            if pid == 1 and year in ground_truth_shares:
                shares = ground_truth_shares[year]
                price = ground_truth_prices[year]
            else:
                shares = rnd_shares()
                price = rnd_price()
            cur.execute(
                "INSERT INTO espp_issuances (program_id, year, shares_issued) VALUES (?, ?, ?);",
                (pid, year, shares),
            )
            cur.execute(
                "INSERT INTO espp_prices (program_id, year, weighted_avg_price) VALUES (?, ?, ?);",
                (pid, year, price),
            )

    # Insert distraction data -------------------------------------------------
    # Dividend history (irrelevant)
    for year in years:
        cur.execute(
            "INSERT INTO dividend_history (year, dividend) VALUES (?, ?);",
            (year, round(random.uniform(0, 2), 2)),
        )

    # Example stock split record (irrelevant)
    cur.execute(
        "INSERT INTO stock_splits (split_date, split_ratio, description) VALUES (?, ?, ?);",
        (datetime(2004, 6, 1).strftime("%Y-%m-%d"), 2.0, "2-for-1 split"),
    )

###############################################################################
# Main entry-point                                                            #
###############################################################################

def create_database(db_path: str):
    _ensure_parent_dir(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_tables(cur)
    _insert_programs(cur)
    _insert_issuances_and_prices(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with ESPP data.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to the SQLite database to create.")
    args = parser.parse_args()

    create_database(args.output)
    print(f"Augmented synthetic database created at: {args.output}")