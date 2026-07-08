import argparse
import os
import sqlite3

"""
Augmented synthetic database generator (corrected).
The previous version failed because it attempted to create a column named
`limit`, which is a reserved keyword in SQLite.  The column has been renamed
`coverage_limit` to avoid the syntax-error.
"""

BEGIN_BALANCE_DATE = "2012-05-31"
BEGIN_BALANCE_AMOUNT = 67436  # in thousands USD

ADJUSTMENT_ROWS = [
    ("Manual reserve true-up", -20000, "2012-09-15"),
    ("Network fee re-estimation", -11781, "2012-11-30"),
]

PAYMENT_ROWS = [
    ("Wire to Network A", -10000, "2013-02-10"),
    ("Wire to Network B", -15000, "2013-03-08"),
    ("Final settlement", -10655, "2013-05-20"),
]

EXTRA_MOVEMENT_ROWS = [
    ("fx_adjustment",   250,  "2012-12-31", "FX translation reserve"),
    ("interest",        120,  "2013-01-31", "Monthly interest accrual"),
    ("reclassification", -50, "2013-04-01", "Chart of account move"),
]

def create_db(db_path: str):
    # Remove any pre-existing file so each run starts clean
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Core schema
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE accrual_balances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            balance_date TEXT NOT NULL,          -- ISO YYYY-MM-DD
            balance_amount REAL NOT NULL         -- thousands USD
        );

        CREATE TABLE movement_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE            -- e.g. adjustment, payment …
        );

        CREATE TABLE accrual_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movement_type_id INTEGER NOT NULL,
            movement_date TEXT NOT NULL,
            amount REAL NOT NULL,
            description TEXT,
            FOREIGN KEY (movement_type_id) REFERENCES movement_types (id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Lookup values for movement_types
    # ------------------------------------------------------------------
    movement_type_names = [
        "adjustment",
        "payment",
        "fx_adjustment",
        "interest",
        "reclassification",
    ]
    cur.executemany("INSERT INTO movement_types (name) VALUES (?);",
                    [(n,) for n in movement_type_names])

    # Helper to fetch id quickly
    def type_id(name: str) -> int:
        cur.execute("SELECT id FROM movement_types WHERE name = ?;", (name,))
        return cur.fetchone()[0]

    # ------------------------------------------------------------------
    # Balances (add some misleading extra years)
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO accrual_balances (balance_date, balance_amount) VALUES (?, ?);",
        [
            ("2011-05-31", 55000),     # red-herring
            (BEGIN_BALANCE_DATE, BEGIN_BALANCE_AMOUNT),  # true beginning balance
            ("2013-05-31", 2014),     # ending balance
            ("2014-05-31", 3000),     # irrelevant future balance
        ],
    )

    # ------------------------------------------------------------------
    # Movements
    # ------------------------------------------------------------------
    for desc, amt, dt in ADJUSTMENT_ROWS:
        cur.execute(
            "INSERT INTO accrual_movements (movement_type_id, movement_date, amount, description) VALUES (?, ?, ?, ?);",
            (type_id("adjustment"), dt, amt, desc),
        )

    for desc, amt, dt in PAYMENT_ROWS:
        cur.execute(
            "INSERT INTO accrual_movements (movement_type_id, movement_date, amount, description) VALUES (?, ?, ?, ?);",
            (type_id("payment"), dt, amt, desc),
        )

    for mtype, amt, dt, desc in EXTRA_MOVEMENT_ROWS:
        cur.execute(
            "INSERT INTO accrual_movements (movement_type_id, movement_date, amount, description) VALUES (?, ?, ?, ?);",
            (type_id(mtype), dt, amt, desc),
        )

    # ------------------------------------------------------------------
    # Irrelevant side tables (noise)
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE insurance_policies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            insurer TEXT,
            policy_number TEXT,
            coverage_limit REAL,  -- renamed from `limit` to avoid keyword clash
            deductible REAL
        );

        CREATE TABLE insurance_claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            policy_id INTEGER,
            claim_date TEXT,
            claimed_amount REAL,
            status TEXT,
            FOREIGN KEY (policy_id) REFERENCES insurance_policies (id)
        );

        CREATE TABLE lawsuits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            caption TEXT,
            filing_date TEXT,
            status TEXT,
            court TEXT
        );
        """
    )

    # Populate dummy rows
    cur.execute(
        "INSERT INTO insurance_policies (insurer, policy_number, coverage_limit, deductible) VALUES ('ACME Ins.', 'POL-123', 30000, 1000);"
    )
    cur.execute(
        "INSERT INTO insurance_claims (policy_id, claim_date, claimed_amount, status) VALUES (1, '2013-04-10', 20000, 'open');"
    )
    cur.execute(
        "INSERT INTO lawsuits (caption, filing_date, status, court) VALUES ('Willingham v. Us', '2012-04-04', 'dismissed', 'N.D. Ga.');"
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite DB file to create")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
