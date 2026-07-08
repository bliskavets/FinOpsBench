import argparse
import sqlite3
import os
import random


###############################################################################
# Synthetic *augmented* finance DB generator                                  #
#                                                                             #
# The goal of the augmented version is to increase the amount of distracting  #
# information and split the useful data across several related tables so that #
# the path to the correct answer requires multiple hops (instrument ->        #
# maturity rows -> compute percentage change).                                #
###############################################################################


def _reset_db(path: str):
    """Delete the database if it already exists so generation is idempotent."""
    if os.path.exists(path):
        os.remove(path)


def _create_schema(cur: sqlite3.Cursor):
    """Create the augmented schema (several related tables)."""

    # Master data for the instruments / schedules we track
    cur.execute(
        """
        CREATE TABLE instruments (
            instrument_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT NOT NULL
        );
        """
    )

    # Yearly maturity amounts per instrument
    cur.execute(
        """
        CREATE TABLE maturities (
            instrument_id INTEGER NOT NULL,
            year TEXT NOT NULL,
            amount INTEGER NOT NULL,  -- stored in thousands of USD
            FOREIGN KEY (instrument_id) REFERENCES instruments(instrument_id)
        );
        """
    )

    # Completely irrelevant but plausible finance-related tables to make the
    # DB noisier and mislead simplistic agents.
    cur.execute(
        """
        CREATE TABLE interest_rates (
            rate_id INTEGER PRIMARY KEY,
            instrument_id INTEGER NOT NULL,
            rate_type TEXT NOT NULL,
            rate REAL NOT NULL,
            as_of DATE NOT NULL,
            FOREIGN KEY (instrument_id) REFERENCES instruments(instrument_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE hedging_contracts (
            hedge_id INTEGER PRIMARY KEY,
            instrument_id INTEGER NOT NULL,
            counterparty TEXT NOT NULL,
            notional INTEGER NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE NOT NULL,
            FOREIGN KEY (instrument_id) REFERENCES instruments(instrument_id)
        );
        """
    )


def _populate_core_data(cur: sqlite3.Cursor):
    """Insert the specific rows that are required to answer the task."""

    # 1) The *useful* instrument – this is the consolidated debt maturity schedule
    cur.execute(
        "INSERT INTO instruments(instrument_id, name, category) VALUES (?,?,?);",
        (1, "Consolidated Debt Maturities", "Debt Schedule"),
    )

    maturities_rows = [
        (1, "2007", 130206),
        (1, "2008", 33117),
        (1, "2009", 372725),
        (1, "2010", 265915),
        (1, "2011", 273761),
        (1, "thereafter", 1261265),
        (1, "total maturities", 2336989),
    ]
    cur.executemany(
        "INSERT INTO maturities(instrument_id, year, amount) VALUES (?,?,?);",
        maturities_rows,
    )

    # 2) Add several *distractor* instruments with random(ish) data ----------------
    random.seed(42)

    distractor_instruments = [
        (2, "Equipment Lease Schedule", "Lease Liability"),
        (3, "Short-term Credit Facility", "Credit"),
        (4, "Series-B Senior Notes", "Debt Schedule"),
    ]
    cur.executemany(
        "INSERT INTO instruments(instrument_id, name, category) VALUES (?,?,?);",
        distractor_instruments,
    )

    years = ["2007", "2008", "2009", "2010", "2011", "thereafter"]
    for inst_id, _, _ in distractor_instruments:
        rows = []
        for y in years:
            # Generate a pseudo-random amount that is *not* equal to the real amounts
            amount = random.randint(10_000, 500_000)
            rows.append((inst_id, y, amount))
        cur.executemany(
            "INSERT INTO maturities(instrument_id, year, amount) VALUES (?,?,?);",
            rows,
        )

    # 3) Populate the irrelevant tables with dummy data ---------------------------
    # Interest rates
    for rate_id in range(1, 11):
        inst_id = random.choice([1, 2, 3, 4])
        rate_type = random.choice(["fixed", "floating"])
        rate = round(random.uniform(2.0, 9.0), 2)
        as_of = f"200{random.randint(6, 9)}-12-31"
        cur.execute(
            "INSERT INTO interest_rates(rate_id, instrument_id, rate_type, rate, as_of) VALUES (?,?,?,?,?);",
            (rate_id, inst_id, rate_type, rate, as_of),
        )

    # Hedging contracts
    for hedge_id in range(1, 6):
        inst_id = random.choice([1, 2, 3, 4])
        counterparty = random.choice(["Bank A", "Bank B", "Bank C"])
        notional = random.randint(50_000, 300_000)
        start_date = f"200{random.randint(5, 8)}-01-01"
        end_date = f"201{random.randint(1, 3)}-12-31"
        cur.execute(
            "INSERT INTO hedging_contracts(hedge_id, instrument_id, counterparty, notional, start_date, end_date) VALUES (?,?,?,?,?,?);",
            (hedge_id, inst_id, counterparty, notional, start_date, end_date),
        )


def create_augmented_db(path: str):
    """Full generation pipeline for the augmented synthetic database."""
    _reset_db(path)
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_core_data(cur)

    conn.commit()
    conn.close()


###############################################################################
# CLI Entrypoint                                                               #
###############################################################################


def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic database successfully created at '{args.output}'.")


if __name__ == "__main__":
    main()
