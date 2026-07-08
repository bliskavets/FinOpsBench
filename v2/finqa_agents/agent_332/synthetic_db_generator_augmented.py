import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

"""
This *augmented* database generator purposefully makes the path to the
solution longer by splitting the information that was previously stored in one
row into several tables and extra (irrelevant) rows.

Schema
------
1. accruals
   -------------
   accrual_id   INTEGER  PRIMARY KEY
   description  TEXT     (e.g.  "Fraud losses, fines and other charges")
   fiscal_year  INTEGER  (e.g. 2013)
   category     TEXT     (arbitrary – "fraud", "legal", "warranty", ...)

2. accrual_activity
   -----------------------------------------------------------------
   activity_id  INTEGER  PRIMARY KEY
   accrual_id   INTEGER  REFERENCES accruals(accrual_id)
   activity_dt  TEXT     (ISO date) – when the activity was recorded
   label        TEXT     (e.g. "balance at may 31 2012")
   amount       INTEGER  (signed, thousands of USD)

   NOTE – *payments* are intentionally **omitted** from this table and moved to
   a separate table to force the agent to take multiple hops.

3. cash_payments
   --------------------------------------------------------------
   payment_id   INTEGER  PRIMARY KEY
   accrual_id   INTEGER  REFERENCES accruals(accrual_id)
   payment_dt   TEXT     (ISO date)
   amount       INTEGER  (negative numbers – cash out-flow)
   method       TEXT     (wire, ach, cheque, etc.)

Only one accrual (accrual_id = 1) is actually required to answer the
question, but we seed several additional *distractor* accruals with random
numbers so that discovery is a little harder.
"""


###############################################################################
# Utility helpers                                                              #
###############################################################################

_FAKE_DESCRIPTIONS = [
    "Legal contingency reserve – ongoing litigation",
    "Warranty reserve – electronics division",
    "Leasehold restoration reserve – AsiaPac region",
    "Environmental remediation reserve – legacy sites",
]


###############################################################################
# Core data for the *target* accrual                                           #
###############################################################################

target_accrual = {
    "accrual_id": 1,
    "description": "Fraud losses, fines and other charges",
    "fiscal_year": 2013,
    "category": "fraud",
    # Activity lines (label, iso_date, amount)
    "activity": [
        ("balance at may 31 2012", "2012-05-31", 67436),
        ("adjustments", "2013-02-28", -31781),
        ("subtotal", "2013-02-28", 35655),
        ("balance at may 31 2013", "2013-05-31", 2014),
    ],
    # Payments are captured *only* in cash_payments table to force a join
    # Keep the split non-uniform so that summation is required.
    "payments": [
        ("2012-10-15", -20000, "wire"),
        ("2013-04-05", -15655, "ach"),
    ],
}

###############################################################################
# Generating distractor accruals                                               #
###############################################################################

def gen_distractor_accrual(accrual_id: int, description: str):
    """Return a dict in the same structure as *target_accrual* but filled
    with meaningless (random) numbers that nevertheless look plausible.
    """
    fiscal_year = random.choice([2012, 2013, 2014])
    category = random.choice(["legal", "warranty", "environmental", "misc"])

    # Random beginning balance between 10k and 100k
    beginning_balance = random.randint(10000, 100000)

    # Random adjustment – bring the subtotal to something
    adjustment = random.randint(-60000, 60000)
    subtotal = beginning_balance + adjustment

    # Random payments split into 1–3 rows – ensure subtotal >= 0 before payments
    n_payments = random.randint(1, 3)
    payments_left = subtotal
    payments = []
    for _ in range(n_payments):
        if _ == n_payments - 1:
            amount = -payments_left  # close out entirely
        else:
            amount = -random.randint(0, payments_left)
            payments_left += amount  # amount is negative
        pay_dt = (date(fiscal_year, 1, 1) + timedelta(days=random.randint(0, 364))).isoformat()
        payments.append((pay_dt, amount, random.choice(["wire", "ach", "cheque"])) )

    ending_balance = subtotal + sum(p[1] for p in payments)  # should be zero or very small

    activity = [
        (f"balance at may 31 {fiscal_year-1}", f"{fiscal_year-1}-05-31", beginning_balance),
        ("adjustments", f"{fiscal_year}-02-28", adjustment),
        ("subtotal", f"{fiscal_year}-02-28", subtotal),
        (f"balance at may 31 {fiscal_year}", f"{fiscal_year}-05-31", ending_balance),
    ]

    return {
        "accrual_id": accrual_id,
        "description": description,
        "fiscal_year": fiscal_year,
        "category": category,
        "activity": activity,
        "payments": payments,
    }


def build_dataset():
    """Return a list with the target accrual dict plus several distractors."""
    dataset = [target_accrual]
    next_id = 2
    for desc in _FAKE_DESCRIPTIONS:
        dataset.append(gen_distractor_accrual(next_id, desc))
        next_id += 1
    return dataset


###############################################################################
# DB creation                                                                  #
###############################################################################

def create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS accruals (
            accrual_id  INTEGER PRIMARY KEY,
            description TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            category    TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS accrual_activity (
            activity_id INTEGER PRIMARY KEY,
            accrual_id  INTEGER NOT NULL,
            activity_dt TEXT NOT NULL,
            label       TEXT NOT NULL,
            amount      INTEGER NOT NULL,
            FOREIGN KEY (accrual_id) REFERENCES accruals(accrual_id)
        );

        CREATE TABLE IF NOT EXISTS cash_payments (
            payment_id INTEGER PRIMARY KEY,
            accrual_id INTEGER NOT NULL,
            payment_dt TEXT NOT NULL,
            amount     INTEGER NOT NULL,
            method     TEXT NOT NULL,
            FOREIGN KEY (accrual_id) REFERENCES accruals(accrual_id)
        );
        """
    )


def insert_dataset(conn: sqlite3.Connection, dataset):
    cur = conn.cursor()

    # Clear any existing data (so that re-running the script is idempotent)
    cur.execute("DELETE FROM cash_payments;")
    cur.execute("DELETE FROM accrual_activity;")
    cur.execute("DELETE FROM accruals;")

    for accrual in dataset:
        cur.execute(
            "INSERT INTO accruals (accrual_id, description, fiscal_year, category) VALUES (?,?,?,?);",
            (
                accrual["accrual_id"],
                accrual["description"],
                accrual["fiscal_year"],
                accrual["category"],
            ),
        )

        cur.executemany(
            "INSERT INTO accrual_activity (accrual_id, activity_dt, label, amount) VALUES (?,?,?,?);",
            [
                (accrual["accrual_id"], dt, lbl, amt)
                for lbl, dt, amt in accrual["activity"]
            ],
        )

        cur.executemany(
            "INSERT INTO cash_payments (accrual_id, payment_dt, amount, method) VALUES (?,?,?,?);",
            [
                (accrual["accrual_id"], dt, amt, method)
                for dt, amt, method in accrual["payments"]
            ],
        )

    conn.commit()


def create_db(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    insert_dataset(conn, build_dataset())

    conn.close()


###############################################################################
# Entry-point                                                                  #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Where to store the SQLite DB.")
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()
