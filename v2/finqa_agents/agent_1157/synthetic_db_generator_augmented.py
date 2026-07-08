import argparse
import os
import sqlite3
from typing import List, Tuple

###############################################################################
# Database schema helpers
###############################################################################

def create_tables(cur: sqlite3.Cursor) -> None:
    """Create an *augmented* collateral-tracking schema.

    The schema purposefully breaks information into several related tables so
    that an agent needs more hops (JOINs or multiple tool calls) to reconstruct
    the figures required by the task.
    """

    # Dimension tables -------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE counterparties (
            counterparty_id   INTEGER PRIMARY KEY,
            name              TEXT NOT NULL,
            credit_rating     TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE instrument_types (
            instrument_type_id INTEGER PRIMARY KEY,
            description        TEXT NOT NULL
        )
        """
    )

    # Fact tables ------------------------------------------------------------
    # Cash collateral – broken down by counterparty
    cur.execute(
        """
        CREATE TABLE cash_collateral_transactions (
            txn_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date   TEXT NOT NULL,              -- ISO date YYYY-MM-DD
            counterparty_id INTEGER NOT NULL,
            direction     TEXT CHECK(direction IN ('received','paid')) NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY(counterparty_id) REFERENCES counterparties(counterparty_id)
        )
        """
    )

    # Liquid-securities collateral – broken down by type of collateral
    cur.execute(
        """
        CREATE TABLE securities_collateral_transactions (
            txn_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date   TEXT NOT NULL,
            instrument_type_id INTEGER NOT NULL,
            direction     TEXT CHECK(direction IN ('received','posted')) NOT NULL,
            amount_billion REAL NOT NULL,
            FOREIGN KEY(instrument_type_id) REFERENCES instrument_types(instrument_type_id)
        )
        """
    )

    # Some additional *noise* tables not relevant to the answer --------------
    cur.execute(
        """
        CREATE TABLE fx_rates (
            fx_date  TEXT NOT NULL,
            currency TEXT NOT NULL,
            rate_to_usd REAL NOT NULL,
            PRIMARY KEY (fx_date, currency)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE derivative_fair_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL,
            book TEXT NOT NULL,
            fair_value_millions REAL NOT NULL
        )
        """
    )

###############################################################################
# Data population helpers                                                     
###############################################################################

def insert_counterparties(cur: sqlite3.Cursor):
    counterparties = [
        (1, "Alpha Bank", "A"),
        (2, "Bravo Capital", "BBB"),
        (3, "Charlie Investments", "AA-"),
        (4, "Delta Securities", "BB+"),
        (5, "Echo Partners", "A-")
    ]
    cur.executemany(
        "INSERT INTO counterparties (counterparty_id, name, credit_rating) VALUES (?,?,?)",
        counterparties,
    )


def insert_instrument_types(cur: sqlite3.Cursor):
    instrument_types = [
        (1, "U.S. Treasuries"),
        (2, "Corporate Bonds"),
        (3, "Mortgage-Backed Securities")
    ]
    cur.executemany(
        "INSERT INTO instrument_types (instrument_type_id, description) VALUES (?,?)",
        instrument_types,
    )


def insert_cash_collateral(cur: sqlite3.Cursor):
    """Insert CASH collateral txns.

    For 2009-12-31 (the date relevant to the task) we break the *received*
    amount of 65 468 million USD into five counterparty-specific rows.  We also
    sprinkle in some *paid* rows and data for other dates to add noise.
    """

    # Desired decomposition for *received* (sums to 65 468)
    received_chunks: List[Tuple[int, float]] = [
        (1, 13_000),  # Alpha Bank
        (2, 15_000),  # Bravo Capital
        (3,  9_000),  # Charlie Investments
        (4, 12_000),  # Delta Securities
        (5, 16_468),  # Echo Partners
    ]

    rows: List[Tuple[str, int, str, float]] = []
    for cp_id, amount in received_chunks:
        rows.append(("2009-12-31", cp_id, "received", amount))

    # Paid rows for the same date (irrelevant to answer)
    paid_rows_2009 = [
        ("2009-12-31", 2, "paid", 10_500),
        ("2009-12-31", 4, "paid", 28_718),  # 10 500 + 28 718 = 39 218 (matches narrative)
    ]

    # Data for a different report date (noise)
    noise_rows = [
        ("2010-12-31", 1, "received", 50_000),
        ("2008-12-31", 3, "received", 47_500),
    ]

    rows.extend(paid_rows_2009)
    rows.extend(noise_rows)

    cur.executemany(
        """
        INSERT INTO cash_collateral_transactions
            (report_date, counterparty_id, direction, amount_millions)
        VALUES (?,?,?,?)
        """,
        rows,
    )


def insert_securities_collateral(cur: sqlite3.Cursor):
    """Insert LIQUID-SECURITIES collateral txns (in billions)."""

    # Received total 15.5 bn split across three instrument types
    received_chunks: List[Tuple[int, float]] = [
        (1, 6.0),   # Treasuries
        (2, 4.5),   # Corporate bonds
        (3, 5.0),   # MBS
    ]

    rows: List[Tuple[str, int, str, float]] = []
    for inst_id, amount in received_chunks:
        rows.append(("2009-12-31", inst_id, "received", amount))

    # Posted rows (not needed for the answer)
    posted_2009 = [
        ("2009-12-31", 1, "posted", 4.2),
        ("2009-12-31", 3, "posted", 7.5),
    ]

    # Noise dates
    noise_rows = [
        ("2010-12-31", 2, "received", 12.3),
        ("2008-12-31", 1, "received", 9.7),
    ]

    rows.extend(posted_2009)
    rows.extend(noise_rows)

    cur.executemany(
        """
        INSERT INTO securities_collateral_transactions
            (report_date, instrument_type_id, direction, amount_billion)
        VALUES (?,?,?,?)
        """,
        rows,
    )


def insert_noise_tables(cur: sqlite3.Cursor):
    """Fill the unrelated tables with arbitrary data."""

    fx_rows = [
        ("2009-12-31", "EUR", 1.44),
        ("2009-12-31", "JPY", 0.011),
        ("2010-12-31", "EUR", 1.32),
    ]
    cur.executemany(
        "INSERT INTO fx_rates (fx_date, currency, rate_to_usd) VALUES (?,?,?)",
        fx_rows,
    )

    fv_rows = [
        ("2009-12-31", "Trading", 1_565_518),
        ("2009-12-31", "Banking", 1_519_183),
        ("2010-12-31", "Trading", 1_612_000),
    ]
    cur.executemany(
        "INSERT INTO derivative_fair_values (report_date, book, fair_value_millions) VALUES (?,?,?)",
        fv_rows,
    )

###############################################################################
# Main entry-point                                                             
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Re-create DB from scratch if it exists
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # Build schema then populate ------------------------------------------------
    create_tables(cur)

    insert_counterparties(cur)
    insert_instrument_types(cur)
    insert_cash_collateral(cur)
    insert_securities_collateral(cur)
    insert_noise_tables(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
