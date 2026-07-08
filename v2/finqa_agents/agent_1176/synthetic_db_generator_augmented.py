import argparse
import sqlite3
import os
import random
from datetime import date, timedelta

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# This is the *augmented* version of the synthetic-database generator.  Compared
# with the minimal DB produced in step-2, the schema here is richer and contains
# many more rows – most of which are irrelevant to the task at hand.  The goal
# is to make tool-selection and reasoning harder for an autonomous agent while
# still keeping the correct answer reachable through a series of API calls that
# will be exposed in tools_augmented.py.
# -----------------------------------------------------------------------------
#  High-level modelling choices
#  ---------------------------
#  1.  We normalise the original single-table design into several related
#      tables (borrowers, facilities, facility_interest_terms, collateral,
#      repayments) so that the information necessary to answer the question is
#      distributed and must be stitched together by the agent/tools.
#  2.  We insert a substantial number of *distractor* facilities in various
#      currencies with a mix of fixed and floating rates.  Only one specific
#      row – the CAD 23.5 million *collateralised credit facility* that funds a
#      “property acquisitions programme” – is relevant to the benchmark
#      question.
# -----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE borrowers (
            id          INTEGER PRIMARY KEY,
            name        TEXT NOT NULL,
            country     TEXT,
            industry    TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE facilities (
            id                  INTEGER PRIMARY KEY,
            borrower_id         INTEGER,
            facility_type       TEXT,      -- e.g. Credit Facility, Term Loan …
            purpose             TEXT,
            currency            TEXT,      -- ISO 4217, e.g. CAD, USD, MXP
            principal_million   REAL,      -- always stored in *millions* of the currency
            term_years          INTEGER,
            collateralised      INTEGER,   -- 1=True, 0=False
            active              INTEGER,   -- 1=True, 0=False (helps add noise)
            FOREIGN KEY (borrower_id) REFERENCES borrowers(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE facility_interest_terms (
            facility_id             INTEGER,
            interest_type           TEXT,   -- FIXED or FLOATING
            interest_rate_percent   REAL,   -- if FIXED, this is the fixed rate; if FLOATING, it is the margin/spread
            benchmark               TEXT,   -- e.g. LIBOR, SOFR (NULL if fixed)
            PRIMARY KEY (facility_id),
            FOREIGN KEY (facility_id) REFERENCES facilities(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE collateral_assets (
            id              INTEGER PRIMARY KEY,
            facility_id     INTEGER,
            asset_type      TEXT,
            location        TEXT,
            value_million   REAL,
            FOREIGN KEY (facility_id) REFERENCES facilities(id)
        );
        """
    )

    # Extra noise – repayments / transactions
    cur.execute(
        """
        CREATE TABLE repayments (
            id              INTEGER PRIMARY KEY,
            facility_id     INTEGER,
            tx_date         TEXT,
            amount_million  REAL,
            FOREIGN KEY (facility_id) REFERENCES facilities(id)
        );
        """
    )

    conn.commit()


def seed_borrowers(conn: sqlite3.Connection):
    cur = conn.cursor()
    borrowers = [
        (1, "Unnamed Real Estate Company", "Canada", "Real Estate"),
        (2, "Lake Buena Vista Hotels LLC", "USA", "Hospitality"),
        (3, "Retailer XYZ", "USA", "Retail"),
        (4, "Acapulco Land Holdings", "Mexico", "Real Estate"),
        (5, "Innovative Tech Corp", "USA", "Technology"),
        (6, "Green Energy Partners", "USA", "Energy"),
    ]
    cur.executemany("INSERT INTO borrowers VALUES (?,?,?,?)", borrowers)
    conn.commit()


def insert_facility_with_interest(cur, facility_row, interest_row):
    cur.execute(
        """
        INSERT INTO facilities (
            id, borrower_id, facility_type, purpose, currency, principal_million,
            term_years, collateralised, active
        ) VALUES (?,?,?,?,?,?,?,?,?);
        """,
        facility_row,
    )
    cur.execute(
        """
        INSERT INTO facility_interest_terms (
            facility_id, interest_type, interest_rate_percent, benchmark
        ) VALUES (?,?,?,?);
        """,
        interest_row,
    )


def seed_facilities(conn: sqlite3.Connection):
    cur = conn.cursor()

    # --- Relevant facility (ID = 100) --------------------------------------
    facility_id = 100
    facility_row = (
        facility_id,  # id
        1,            # borrower_id -> Unnamed Real Estate Company
        "Credit Facility",
        "Execution of property acquisitions program",
        "CAD",
        23.5,
        2,
        1,  # collateralised
        1,  # active
    )
    interest_row = (facility_id, "FIXED", 8.5, None)
    insert_facility_with_interest(cur, facility_row, interest_row)

    # -----------------------------------------------------------------------
    # Distractor facilities – a mixture of currencies, terms, borrowers …
    # -----------------------------------------------------------------------
    random.seed(42)
    borrowers = [1, 2, 3, 4, 5, 6]
    currencies = ["USD", "CAD", "MXP", "EUR", "GBP"]
    purposes = [
        "General corporate purposes",
        "Refinancing existing debt",
        "Land acquisition",
        "Expansion of retail stores",
        "Green energy projects",
        "Technology R&D funding",
    ]

    facility_id_counter = 101
    for _ in range(60):  # 60 extra facilities for noise
        b_id = random.choice(borrowers)
        purpose = random.choice(purposes)
        currency = random.choice(currencies)
        principal = round(random.uniform(5, 100), 1)  # 5-100 million
        term_years = random.choice([1, 2, 3, 5, 7, 10])
        collateralised = random.choice([0, 1])
        active = random.choice([0, 1])
        facility_type = random.choice(["Term Loan", "Credit Facility", "Revolver"])

        facility_row = (
            facility_id_counter,
            b_id,
            facility_type,
            purpose,
            currency,
            principal,
            term_years,
            collateralised,
            active,
        )

        # Interest terms
        interest_type = random.choice(["FIXED", "FLOATING"])
        if interest_type == "FIXED":
            rate = round(random.uniform(3.0, 15.0), 2)
            benchmark = None
        else:
            rate = round(random.uniform(1.50, 5.00), 2)  # the spread over benchmark
            benchmark = random.choice(["LIBOR", "SOFR", "EURIBOR"])

        interest_row = (
            facility_id_counter,
            interest_type,
            rate,
            benchmark,
        )

        insert_facility_with_interest(cur, facility_row, interest_row)
        facility_id_counter += 1

    conn.commit()


def seed_collateral(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Add one collateral record for the *relevant* facility
    cur.execute(
        "INSERT INTO collateral_assets (facility_id, asset_type, location, value_million)"
        " VALUES (100, 'Real Estate', 'Nation wide (Canada)', 40.0);"
    )

    # Add random collateral rows for other facilities (noise)
    asset_types = ["Real Estate", "Inventory", "Equipment", "IP Portfolio"]
    locations = ["USA", "Canada", "Mexico", "Germany", "UK"]
    for facility_id in range(101, 161):
        if random.choice([True, False]):
            cur.execute(
                "INSERT INTO collateral_assets (facility_id, asset_type, location, value_million)"
                " VALUES (?,?,?,?);",
                (
                    facility_id,
                    random.choice(asset_types),
                    random.choice(locations),
                    round(random.uniform(5.0, 200.0), 1),
                ),
            )

    conn.commit()


def seed_repayments(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Produce a few arbitrary repayment rows – completely irrelevant to the task.
    start_date = date(2021, 1, 1)
    for facility_id in range(100, 161):
        for _ in range(random.randint(0, 5)):
            delta_days = random.randint(0, 365 * 2)
            tx_date = start_date + timedelta(days=delta_days)
            amount = round(random.uniform(0.1, 10.0), 2)
            cur.execute(
                "INSERT INTO repayments (facility_id, tx_date, amount_million) VALUES (?,?,?);",
                (facility_id, tx_date.isoformat(), amount),
            )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    # Remove any existing DB so that reruns start fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_borrowers(conn)
        seed_facilities(conn)
        seed_collateral(conn)
        seed_repayments(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
