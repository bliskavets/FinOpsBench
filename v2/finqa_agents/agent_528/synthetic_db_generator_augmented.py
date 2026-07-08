import argparse
import os
import sqlite3
from random import randint, choice
from datetime import datetime, timedelta

"""
Augmented Synthetic Finance DB Generator
---------------------------------------
This script **extends** the very small schema that was created in
`synthetic_db_generator.py` and turns it into a richer, more realistic
(finance-flavoured) environment.  The original problem only needs
information about Asset Retirement Obligation (ARO) balances for one
company during 2009-2011, but here we introduce:

1.   Multiple companies (so an agent must filter by the correct one).
2.   Historical balances before and after the period of interest, plus
     balances for other companies (adding noise / traps).
3.   A split of yearly snapshots into their *components* (opening
     balance, additions, accretion, payments, closing balance) stored in
     a separate table.  Only the **closing** component represents the
     figure needed for the net-increase calculation, thus another
     potential distraction.
4.   An obligations table that records granular events linked to
     specific *facilities*; completely unnecessary for the answer but
     plausible in a real system.

The canonical answer (net increase = 22) **remains obtainable** by
reading the *closing* snapshots for the company "SampleCo" on
2009-01-01 (opening of the period) and 2011-12-31 (end of the period).
"""

###############################################################################
# Helper utilities                                                             #
###############################################################################

COMPANIES = [
    (1, "SampleCo"),   # <- the company described in the scenario
    (2, "OtherCorp"),   # noise
    (3, "AcmeIndustries"),  # more noise
]

SCENARIO_BALANCES = [
    # company_id, snapshot_date, label, balance_millions
    (1, "2009-01-01", "balance at january 1 2009", 3),
    (1, "2009-12-31", "balance at december 31 2009", 3),
    (1, "2010-12-31", "balance at december 31 2010", 20),
    (1, "2011-12-31", "balance at december 31 2011", 25),
]

EXTRA_BALANCES_SAMPLECO = [
    (1, "2007-12-31", "balance at december 31 2007", 2),
    (1, "2008-12-31", "balance at december 31 2008", 2),
    (1, "2012-12-31", "balance at december 31 2012", 30),
]

# Generate random dummy balances for the other companies (pure distraction)
def _generate_other_company_balances(company_id: int):
    balances = []
    year = 2008
    balance = randint(1, 10)
    for _ in range(6):  # years 2008-2013 inclusive
        date_str = f"{year}-12-31"
        label = f"balance at december 31 {year}"
        balances.append((company_id, date_str, label, balance))
        # Random walk the balance so it looks realistic
        balance += randint(-3, 5)
        balance = max(balance, 0)
        year += 1
    return balances

###############################################################################
# Database creation                                                            #
###############################################################################

def create_database(db_path: str):
    # Make the script idempotent
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable foreign keys for referential integrity
    cur.execute("PRAGMA foreign_keys = ON;")

    #######################################################################
    # Core reference tables
    #######################################################################

    cur.execute(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.executemany("INSERT INTO companies (id, name) VALUES (?, ?);", COMPANIES)

    #######################################################################
    # Facilities (noise, referenced by obligations)
    #######################################################################

    cur.execute(
        """
        CREATE TABLE facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            location TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )

    # Insert a handful of fake facilities per company
    for company_id, _ in COMPANIES:
        for i in range(3):
            fac_name = f"Facility_{company_id}_{i}"
            location = choice(["TX", "CA", "NY", "PA", "LA"])
            cur.execute(
                "INSERT INTO facilities (company_id, name, location) VALUES (?, ?, ?);",
                (company_id, fac_name, location),
            )

    #######################################################################
    # Yearly ARO balance snapshots (closing balances) – **key table**
    #######################################################################

    cur.execute(
        """
        CREATE TABLE aro_balance_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            snapshot_date TEXT NOT NULL,      -- YYYY-MM-DD
            label TEXT NOT NULL,
            balance_millions INTEGER NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )

    # Insert the canonical scenario balances
    cur.executemany(
        """
        INSERT INTO aro_balance_snapshots (company_id, snapshot_date, label, balance_millions)
        VALUES (?, ?, ?, ?);
        """,
        SCENARIO_BALANCES + EXTRA_BALANCES_SAMPLECO,
    )

    # Insert noisy balances for the other companies
    noisy = _generate_other_company_balances(2) + _generate_other_company_balances(3)
    cur.executemany(
        """
        INSERT INTO aro_balance_snapshots (company_id, snapshot_date, label, balance_millions)
        VALUES (?, ?, ?, ?);
        """,
        noisy,
    )

    #######################################################################
    # Components of each yearly snapshot – opening, additions, etc.
    # Not required for the solution but adds another indirection.
    #######################################################################

    cur.execute(
        """
        CREATE TABLE aro_snapshot_components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_id INTEGER NOT NULL,
            component_type TEXT NOT NULL,          -- e.g. 'opening', 'additions', 'accretion', 'payments', 'closing'
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (snapshot_id) REFERENCES aro_balance_snapshots(id)
        );
        """
    )

    # Populate components for SampleCo snapshots only (others left blank intentionally)
    cur.execute(
        "SELECT id, balance_millions FROM aro_balance_snapshots WHERE company_id = 1;"
    )
    for snapshot_id, closing_balance in cur.fetchall():
        # For illustration: opening = closing - random(0-5), additions random(0-3), rest accretion/payments 0
        opening = max(closing_balance - randint(0, 5), 0)
        additions = closing_balance - opening  # simplistic formula
        for ctype, amount in [
            ("opening", opening),
            ("additions", additions),
            ("accretion", 0),
            ("payments", 0),
            ("closing", closing_balance),
        ]:
            cur.execute(
                """
                INSERT INTO aro_snapshot_components (snapshot_id, component_type, amount_millions)
                VALUES (?, ?, ?);
                """,
                (snapshot_id, ctype, amount),
            )

    #######################################################################
    # Individual obligation events per facility (noise)
    #######################################################################

    cur.execute(
        """
        CREATE TABLE aro_obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_id INTEGER NOT NULL,
            obligation_date TEXT NOT NULL,
            description TEXT NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (facility_id) REFERENCES facilities(id)
        );
        """
    )

    # Insert lots of irrelevant obligations just to clutter the DB
    cur.execute("SELECT id FROM facilities;")
    facility_ids = [row[0] for row in cur.fetchall()]
    start = datetime(2007, 1, 1)
    for _ in range(120):
        facility_id = choice(facility_ids)
        # random date within ~6 years
        rand_days = randint(0, 6 * 365)
        obligation_date = (start + timedelta(days=rand_days)).strftime("%Y-%m-%d")
        description = choice([
            "obligation relating to the future retirement of a facility",
            "asbestos remediation accrual",
            "asset decommissioning provision",
        ])
        amount = randint(0, 20)
        cur.execute(
            """
            INSERT INTO aro_obligations (facility_id, obligation_date, description, amount_millions)
            VALUES (?, ?, ?, ?);
            """,
            (facility_id, obligation_date, description, amount),
        )

    #######################################################################
    # Finish
    #######################################################################

    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point                                                              #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database for the ARO scenario.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
