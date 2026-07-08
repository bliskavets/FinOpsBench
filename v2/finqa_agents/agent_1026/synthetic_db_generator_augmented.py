import argparse
import sqlite3
from pathlib import Path
import random

"""
This augmented DB generator introduces a richer schema and plenty of extra, potentially misleading
rows so that an agent has to join and filter correctly to recover the numbers that matter for
Analog Devices, Inc.’s operating-lease schedule.

Schema overview
---------------
1. companies
   ├─ company_id  (PK)
   └─ name

2. lease_contracts
   ├─ lease_id    (PK)
   ├─ company_id  (FK → companies)
   ├─ lease_type  (e.g. operating, capital, finance)
   └─ inception_fiscal_year  (numeric label, 2015 for the target company)

3. lease_payments
   ├─ payment_id  (PK)
   ├─ lease_id    (FK → lease_contracts)
   ├─ year_offset (1 for first year after inception, 2 for second … 6 represents “later years”)
   └─ amount_usd  (integer, whole dollars)

4. pension_expense, legal_reserves, etc. — completely irrelevant noise tables added to make the
   environment look more realistic / distracting.
"""

TARGET_COMPANY = "Analog Devices, Inc."

#   (offset , amount) taken from the disclosure
ADI_OPERATING_LEASE_SCHEDULE = [
    (1, 21780),
    (2, 16305),
    (3, 8670),
    (4, 4172),
    (5, 3298),
    (6, 5263),   # offset 6 means “after five years”
]

OTHER_COMPANIES = [
    "Random Tech Corp.",
    "Future Gadgets Ltd.",
    "Widget Makers LLC",
]

LEASE_TYPES = ["operating", "capital", "finance"]

def create_augmented_db(db_path: str):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop everything so the script is idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS lease_payments;
        DROP TABLE IF EXISTS lease_contracts;
        DROP TABLE IF EXISTS companies;

        DROP TABLE IF EXISTS pension_expense;
        DROP TABLE IF EXISTS legal_reserves;
        """
    )

    # Create core tables
    cur.execute(
        """
        CREATE TABLE companies (
            company_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE lease_contracts (
            lease_id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id            INTEGER NOT NULL,
            lease_type            TEXT    NOT NULL,
            inception_fiscal_year INTEGER NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE lease_payments (
            payment_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            lease_id    INTEGER NOT NULL,
            year_offset INTEGER NOT NULL,   -- 1, 2, … 6(=after 5yrs)
            amount_usd  INTEGER NOT NULL,
            FOREIGN KEY (lease_id) REFERENCES lease_contracts(lease_id)
        )
        """
    )

    # Noise tables to confuse navigation / add realism ------------------------------------------------
    cur.execute(
        """
        CREATE TABLE pension_expense (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id    INTEGER NOT NULL,
            fiscal_year   INTEGER NOT NULL,
            expense_usd   INTEGER NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE legal_reserves (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id    INTEGER NOT NULL,
            claim_type    TEXT    NOT NULL,
            reserve_usd   INTEGER NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        )
        """
    )

    # Insert companies --------------------------------------------------------------------------------
    cur.execute("INSERT INTO companies (name) VALUES (?)", (TARGET_COMPANY,))
    target_company_id = cur.lastrowid

    for comp in OTHER_COMPANIES:
        cur.execute("INSERT INTO companies (name) VALUES (?)", (comp,))

    # Insert lease contracts -------------------------------------------------------------------------
    # Target company – one operating lease contract relevant for the question
    cur.execute(
        """
        INSERT INTO lease_contracts (company_id, lease_type, inception_fiscal_year)
        VALUES (?, ?, ?)
        """,
        (target_company_id, "operating", 2015),
    )
    adi_operating_lease_id = cur.lastrowid

    # Some extra contracts for the target company (noise)
    for lt in ["capital", "finance"]:
        cur.execute(
            "INSERT INTO lease_contracts (company_id, lease_type, inception_fiscal_year) VALUES (?,?,?)",
            (target_company_id, lt, 2015),
        )

    # Contracts for other companies (noise)
    cur.execute("SELECT company_id FROM companies WHERE name <> ?", (TARGET_COMPANY,))
    other_company_ids = [row[0] for row in cur.fetchall()]
    for cid in other_company_ids:
        for lt in LEASE_TYPES:
            cur.execute(
                "INSERT INTO lease_contracts (company_id, lease_type, inception_fiscal_year) VALUES (?,?,?)",
                (cid, lt, 2015),
            )

    # Insert lease payments --------------------------------------------------------------------------
    # The actual schedule for the relevant operating lease
    cur.executemany(
        "INSERT INTO lease_payments (lease_id, year_offset, amount_usd) VALUES (?,?,?)",
        [ (adi_operating_lease_id, off, amt) for off, amt in ADI_OPERATING_LEASE_SCHEDULE ],
    )

    # Noise payments for every other lease contract (randomised)
    cur.execute("SELECT lease_id FROM lease_contracts WHERE lease_id <> ?", (adi_operating_lease_id,))
    noise_lease_ids = [r[0] for r in cur.fetchall()]
    for lid in noise_lease_ids:
        # create 6 payments each but random amounts between 1k and 30k
        payments = [ (lid, off, random.randint(1000, 30000)) for off in range(1,7) ]
        cur.executemany("INSERT INTO lease_payments (lease_id, year_offset, amount_usd) VALUES (?,?,?)", payments)

    # Insert totally irrelevant data into noise tables -----------------------------------------------
    for cid in [target_company_id] + other_company_ids:
        # pension_expense for 3 years
        for fy in (2013, 2014, 2015):
            cur.execute(
                "INSERT INTO pension_expense (company_id, fiscal_year, expense_usd) VALUES (?,?,?)",
                (cid, fy, random.randint(10_000_000, 50_000_000)),
            )
        # legal reserves entries
        for claim in ("patent", "contract", "environment"):
            cur.execute(
                "INSERT INTO legal_reserves (company_id, claim_type, reserve_usd) VALUES (?,?,?)",
                (cid, claim, random.randint(1_000_000, 5_000_000)),
            )

    conn.commit()
    conn.close()
    print(f"Augmented synthetic DB created at {db_path}")


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written.",
    )
    args = parser.parse_args()
    create_augmented_db(args.output)

if __name__ == "__main__":
    main()
