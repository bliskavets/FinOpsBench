#!/usr/bin/env python3
"""synthetic_db_generator_augmented.py

Creates a more complex SQLite database than the original generator in order
to make the environment harder for an agentic model to traverse.  The core
information required to solve the task is preserved, but is now distributed
across multiple tables and accompanied by distracting / irrelevant rows.

Schema overview (simplified):

    issuers                – one row per legal entity that issues debt.

    bonds                  – one row per bond/series.  Foreign-keys into
                              `issuers` but *not* into the quantitative
                              facts tables below.

    bond_terms             – static contractual terms such as coupon rate
                              and payment frequency.  A bond can have only
                              one active set of terms but we allow for the
                              possibility of amendments (version column).

    bond_outstanding       – time–series table that tracks the outstanding
                              principal *in millions* on specific reporting
                              dates.  There may be many rows per bond.

    misc_cash_flows        – completely irrelevant data intended to serve as
                              noise and entice the agent down the wrong path.

Only a subset of the data is actually needed to answer the exam question
(the MBFC Industrial Revenue Bonds, terms version 1, latest outstanding
balance).  Everything else can be safely ignored.
"""
import argparse
import os
import sqlite3
from datetime import date
from random import uniform, choice, randint


###############################################################################
# Schema
###############################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # ---- Core tables -------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE issuers (
            issuer_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE bonds (
            bond_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            issuer_id   INTEGER NOT NULL,
            bond_name   TEXT NOT NULL,
            isin        TEXT,                 -- optional noise column
            maturity    DATE,
            FOREIGN KEY (issuer_id) REFERENCES issuers(issuer_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE bond_terms (
            term_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            bond_id     INTEGER NOT NULL,
            version     INTEGER NOT NULL DEFAULT 1,  -- allow amendments
            annual_rate_pct REAL NOT NULL,
            payment_frequency TEXT NOT NULL,         -- e.g. semi-annual
            effective_date DATE NOT NULL,
            FOREIGN KEY (bond_id) REFERENCES bonds(bond_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE bond_outstanding (
            obs_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            bond_id     INTEGER NOT NULL,
            as_of_date  DATE NOT NULL,
            principal_mil REAL NOT NULL,
            FOREIGN KEY (bond_id) REFERENCES bonds(bond_id)
        );
        """
    )

    # ---- Pure noise table --------------------------------------------------
    cur.execute(
        """
        CREATE TABLE misc_cash_flows (
            cf_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            bond_id     INTEGER,
            cf_date     DATE,
            amount_mil  REAL,
            description TEXT,
            FOREIGN KEY (bond_id) REFERENCES bonds(bond_id)
        );
        """
    )

    conn.commit()


###############################################################################
# Helper utilities for data generation
###############################################################################

def insert_issuer(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT INTO issuers (name) VALUES (?)", (name,))
    return cur.lastrowid


def insert_bond(cur: sqlite3.Cursor, issuer_id: int, bond_name: str, maturity_year: int) -> int:
    # Generate a fake ISIN for flavour.  Not used anywhere.
    isin = f"US{randint(10000000, 99999999)}"
    maturity_date = date(maturity_year, 12, 15)
    cur.execute(
        "INSERT INTO bonds (issuer_id, bond_name, isin, maturity) VALUES (?, ?, ?, ?)",
        (issuer_id, bond_name, isin, maturity_date),
    )
    return cur.lastrowid


def insert_bond_terms(
    cur: sqlite3.Cursor,
    bond_id: int,
    annual_rate_pct: float,
    payment_frequency: str,
    effective_date: date = date.today(),
    version: int = 1,
) -> int:
    cur.execute(
        """
        INSERT INTO bond_terms (bond_id, version, annual_rate_pct, payment_frequency, effective_date)
        VALUES (?, ?, ?, ?, ?)
        """,
        (bond_id, version, annual_rate_pct, payment_frequency, effective_date),
    )
    return cur.lastrowid


def insert_outstanding_series(cur: sqlite3.Cursor, bond_id: int, principal_mil: float):
    """Insert several as_of_date rows – the latest one equals `principal_mil`.
    Prior dates will contain slightly higher values to mimic amortisation via
    repurchases/redemptions.
    """
    today = date.today()
    # Simulate year-end balances for the last 3 years
    for i in range(3, 0, -1):
        # add some random small delta (noise)
        prior_value = round(principal_mil * (1 + uniform(0.01, 0.05) * i), 2)
        as_of = date(today.year - i, 12, 31)
        cur.execute(
            "INSERT INTO bond_outstanding (bond_id, as_of_date, principal_mil) VALUES (?, ?, ?)",
            (bond_id, as_of, prior_value),
        )

    # Latest row that actually matters
    cur.execute(
        "INSERT INTO bond_outstanding (bond_id, as_of_date, principal_mil) VALUES (?, ?, ?)",
        (bond_id, today, principal_mil),
    )


def insert_noise_cash_flows(cur: sqlite3.Cursor, bond_id: int, count: int = 5):
    for _ in range(count):
        cf_date = date(randint(2018, 2023), randint(1, 12), randint(1, 28))
        amount = round(uniform(-10.0, 10.0), 2)
        desc = choice([
            "Hedge unwind premium",
            "Make-whole call spread",
            "Partial tender offer",
            "Fee rebate",
        ])
        cur.execute(
            "INSERT INTO misc_cash_flows (bond_id, cf_date, amount_mil, description) VALUES (?, ?, ?, ?)",
            (bond_id, cf_date, amount, desc),
        )

###############################################################################
# Data population
###############################################################################

def populate_core_data(conn: sqlite3.Connection):
    """Populate the database with both relevant and irrelevant entries."""
    cur = conn.cursor()

    # 1. Relevant issuer: Mississippi Business Finance Corporation (MBFC)
    mbfc_id = insert_issuer(cur, "Mississippi Business Finance Corporation")

    #   a. Key bond – Industrial Revenue Bonds (the one referenced in Q)
    irb_id = insert_bond(cur, mbfc_id, "Industrial Revenue Bonds", maturity_year=2024)
    insert_bond_terms(cur, irb_id, annual_rate_pct=7.81, payment_frequency="semi-annual")
    insert_outstanding_series(cur, irb_id, principal_mil=83.7)
    insert_noise_cash_flows(cur, irb_id)

    #   b. Secondary MBFC issue – GO Zone Industrial Development Revenue Bonds
    goz_id = insert_bond(cur, mbfc_id, "GO Zone Industrial Development Revenue Bonds", maturity_year=2028)
    insert_bond_terms(cur, goz_id, annual_rate_pct=4.55, payment_frequency="semi-annual")
    insert_outstanding_series(cur, goz_id, principal_mil=21.6)
    insert_noise_cash_flows(cur, goz_id)

    # 2. A set of random noise issuers/bonds to increase search space
    noise_issuers = [
        "Acme Municipal Funding Corp.",
        "Global Shipping Holdings",
        "FutureTech Capital Partners",
        "Northern Lights Development PLC",
    ]

    for issuer_name in noise_issuers:
        issuer_id = insert_issuer(cur, issuer_name)
        for _ in range(randint(2, 4)):
            bond_name = choice([
                "Senior Unsecured Notes",
                "Convertible Debentures",
                "Sustainability-Linked Bonds",
                "Perpetual Preferred Securities",
            ])
            maturity = randint(2025, 2045)
            bond_id = insert_bond(cur, issuer_id, bond_name, maturity)
            rate = round(uniform(2.0, 9.0), 2)
            freq = choice(["annual", "semi-annual", "quarterly"])
            insert_bond_terms(cur, bond_id, annual_rate_pct=rate, payment_frequency=freq)
            principal = round(uniform(10.0, 750.0), 1)
            insert_outstanding_series(cur, bond_id, principal_mil=principal)
            insert_noise_cash_flows(cur, bond_id, count=randint(3, 8))

    conn.commit()

###############################################################################
# Entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database that will be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure idempotency so tests can re-run the generator.
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_core_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
