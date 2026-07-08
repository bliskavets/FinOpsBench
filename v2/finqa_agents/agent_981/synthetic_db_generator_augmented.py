import argparse
import sqlite3
import random
from typing import List, Tuple

# ----------------------------------------------------------------------------
# CONSTANT DATA FOR THE "CAPITAL LEASE OBLIGATIONS" SCHEDULE (the schedule that
# is actually needed to answer the question).  These numbers are taken directly
# from the disclosure in the scenario.
# ----------------------------------------------------------------------------
CAPITAL_LEASE_PAYMENT_ROWS: List[Tuple[str, int]] = [
    ("2016", 76676),
    ("2017", 75874),
    ("2018", 75849),
    ("2019", 50320),
    ("2020", 48000),
    ("thereafter", 64000),
]
CAPITAL_LEASE_TOTAL_MIN_PAYMENTS = 390719

# ----------------------------------------------------------------------------
# Additional *noise* schedules that are irrelevant for the question.  These are
# created purely to increase the search space and make the DB more realistic.
# ----------------------------------------------------------------------------
NOISE_SCHEDULE_NAMES = [
    "Vehicle Operating Leases", "Retail Store Leases", "Equipment Rentals",
    "Cloud-Hosting Commitments", "Foreign Subsidiary LOCs"
]

# Each noise schedule will get a random set of yearly rows.
YEARS = ["2016", "2017", "2018", "2019", "2020", "thereafter"]

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # A schedule captures one disclosure table (e.g., capital lease obligations).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS schedules (
            schedule_id INTEGER PRIMARY KEY,
            description TEXT NOT NULL
        );
        """
    )

    # Individual annual (or bucket) rows live here.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS payment_schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            schedule_id INTEGER NOT NULL,
            year_label TEXT NOT NULL,
            amount INTEGER NOT NULL,
            FOREIGN KEY (schedule_id) REFERENCES schedules(schedule_id)
        );
        """
    )

    # Summary rows (such as "total minimum lease payments") live separately so
    # that an agent must JOIN or make an additional query.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS payment_summaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            schedule_id INTEGER NOT NULL,
            summary_label TEXT NOT NULL,
            amount INTEGER NOT NULL,
            FOREIGN KEY (schedule_id) REFERENCES schedules(schedule_id)
        );
        """
    )

    # Completely unrelated tables to add more distraction.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_assets (
            asset_id INTEGER PRIMARY KEY AUTOINCREMENT,
            schedule_id INTEGER,
            asset_name TEXT,
            cost_basis INTEGER,
            accumulated_depr INTEGER,
            FOREIGN KEY (schedule_id) REFERENCES schedules(schedule_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS other_debts (
            debt_id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT,
            maturity_year INTEGER,
            face_amount INTEGER
        );
        """
    )

    conn.commit()


def insert_capital_lease_schedule(conn: sqlite3.Connection, schedule_id: int = 1):
    """Insert the authoritative capital-lease schedule (needed for the task)."""
    cur = conn.cursor()
    # Insert schedule metadata
    cur.execute(
        "INSERT INTO schedules (schedule_id, description) VALUES (?, ?);",
        (schedule_id, "Capital Lease Obligations")
    )

    # Yearly/bucket rows
    cur.executemany(
        "INSERT INTO payment_schedule (schedule_id, year_label, amount) VALUES (?, ?, ?);",
        [(schedule_id, lbl, amt) for (lbl, amt) in CAPITAL_LEASE_PAYMENT_ROWS]
    )

    # Summary rows
    cur.execute(
        "INSERT INTO payment_summaries (schedule_id, summary_label, amount) VALUES (?, ?, ?);",
        (schedule_id, "total minimum lease payments", CAPITAL_LEASE_TOTAL_MIN_PAYMENTS)
    )

    conn.commit()


def _random_amount() -> int:
    "Return a random 5-digit integer to mimic thousands of dollars figures."
    return random.randint(20000, 90000)


def insert_noise_schedules(conn: sqlite3.Connection, starting_id: int = 2):
    """Populate the DB with several distracting schedules and data."""
    cur = conn.cursor()
    schedule_id = starting_id
    for name in NOISE_SCHEDULE_NAMES:
        # Insert schedule row
        cur.execute(
            "INSERT INTO schedules (schedule_id, description) VALUES (?, ?);",
            (schedule_id, name)
        )
        # Insert yearly rows (all the years present, but random numbers)
        for yr in YEARS:
            cur.execute(
                "INSERT INTO payment_schedule (schedule_id, year_label, amount) VALUES (?, ?, ?);",
                (schedule_id, yr, _random_amount())
            )
        # Insert a (useless for us) total summary that is *not* the real figure.
        fake_total = sum(_random_amount() for _ in range(6))
        cur.execute(
            "INSERT INTO payment_summaries (schedule_id, summary_label, amount) VALUES (?, ?, ?);",
            (schedule_id, "total minimum lease payments", fake_total)
        )
        schedule_id += 1

    conn.commit()


def insert_misc_data(conn: sqlite3.Connection):
    """Populate unrelated tables just for extra noise."""
    cur = conn.cursor()
    # A handful of lease assets linked to various schedules
    assets = [
        (1, "Spacecraft Transponder", 250000, 175000),
        (2, "Fleet Vehicles", 32000, 8000),
        (3, "Retail Fixtures", 45000, 12000),
    ]
    cur.executemany(
        "INSERT INTO lease_assets (schedule_id, asset_name, cost_basis, accumulated_depr) VALUES (?, ?, ?, ?);",
        assets
    )

    # Some random other debt instruments
    for _ in range(10):
        cur.execute(
            "INSERT INTO other_debts (description, maturity_year, face_amount) VALUES (?, ?, ?);",
            (
                random.choice(["Senior Notes", "Subordinated Notes", "Term Loan", "Bank Revolver"]),
                random.randint(2017, 2030),
                random.randint(100000, 2000000),
            )
        )

    conn.commit()


def populate_database(conn: sqlite3.Connection):
    insert_capital_lease_schedule(conn)
    insert_noise_schedules(conn)
    insert_misc_data(conn)


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_database(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
