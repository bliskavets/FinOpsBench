import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py  (FIXED)
------------------------------------------------
This augmented DB generator is identical in intent to the previous version but
eliminates a UNIQUE-constraint violation that occurred when duplicate
(plan_id, fiscal_year) keys were inserted into **plan_liabilities**.

Root-cause: we first built a full grid of random liability rows (including the
Mastercard-Severance rows for 2007 & 2008) *and then* appended the true values
for those exact keys, creating duplicates.  Inserting those duplicates broke
the PRIMARY-KEY constraint.

Fix strategy:
1.  Track the special (plan_id, year) keys that we intend to overwrite.
2.  While populating the random data, simply *skip* those keys so no duplicate
    is ever generated.
This keeps the logic simple and deterministic while retaining all original
functionality.
"""

def create_schema(con: sqlite3.Connection) -> None:
    cur = con.cursor()

    # 1. companies ---------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY,
            company_name TEXT NOT NULL
        );
        """
    )

    # 2. benefit_plans ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE benefit_plans (
            plan_id   INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            plan_name TEXT NOT NULL,
            plan_type TEXT CHECK(plan_type IN ('Severance', 'Pension', 'Healthcare')),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )

    # 3. plan_liabilities ---------------------------------------------------
    cur.execute(
        """
        CREATE TABLE plan_liabilities (
            plan_id      INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            liability_usd INTEGER NOT NULL,
            PRIMARY KEY (plan_id, fiscal_year),
            FOREIGN KEY (plan_id) REFERENCES benefit_plans(plan_id)
        );
        """
    )

    # 4. currencies (pure distraction) -------------------------------------
    cur.execute(
        """
        CREATE TABLE currencies (
            iso_code TEXT PRIMARY KEY,
            usd_rate REAL NOT NULL,
            as_of    DATE NOT NULL
        );
        """
    )

    # 5. notes (distraction) -----------------------------------------------
    cur.execute(
        """
        CREATE TABLE notes (
            note_id   INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            note_text TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )
    con.commit()


def populate_data(con: sqlite3.Connection) -> None:
    cur = con.cursor()

    # ------------------------------------------------------------------
    # Companies
    # ------------------------------------------------------------------
    companies = [
        (1, "Mastercard"),
        (2, "Visa"),
        (3, "American Express"),
        (4, "Discover"),
    ]
    cur.executemany("INSERT INTO companies VALUES (?, ?);", companies)

    # ------------------------------------------------------------------
    # Benefit plans (each company gets a Severance plan plus two distractors)
    # ------------------------------------------------------------------
    plan_rows = []
    plan_id_counter = 1
    mastercard_severance_plan_id = None  # capture for later use
    random.seed(42)

    for company_id, _company_name in companies:
        # Mandatory Severance plan
        plan_rows.append((plan_id_counter, company_id, "Severance Plan", "Severance"))
        if company_id == 1:  # Mastercard
            mastercard_severance_plan_id = plan_id_counter
        plan_id_counter += 1

        # Irrelevant extra plans
        for extra in ["Pension Plan", "Healthcare Post-Retirement"]:
            plan_rows.append(
                (
                    plan_id_counter,
                    company_id,
                    extra,
                    random.choice(["Pension", "Healthcare"]),
                )
            )
            plan_id_counter += 1

    cur.executemany("INSERT INTO benefit_plans VALUES (?, ?, ?, ?);", plan_rows)

    # Safety check – should *never* be None
    if mastercard_severance_plan_id is None:
        raise RuntimeError("Failed to capture Mastercard Severance plan_id.")

    # ------------------------------------------------------------------
    # plan_liabilities
    # ------------------------------------------------------------------
    liability_rows = []

    # (plan_id, fiscal_year) keys that we want to reserve for the *true* data
    protected_keys = {
        (mastercard_severance_plan_id, 2007),
        (mastercard_severance_plan_id, 2008),
    }

    # Generate random liabilities 2005-2012 for **all** plans, except protected
    for plan_id, _, _, _ in plan_rows:
        for year in range(2005, 2013):
            if (plan_id, year) in protected_keys:
                continue  # will insert the real numbers later
            liability_rows.append((plan_id, year, random.randint(20000, 80000)))

    # Insert the real numbers for the benchmark question
    liability_rows.extend(
        [
            (mastercard_severance_plan_id, 2007, 56172),
            (mastercard_severance_plan_id, 2008, 63863),
        ]
    )

    cur.executemany(
        "INSERT INTO plan_liabilities(plan_id, fiscal_year, liability_usd) VALUES (?, ?, ?);",
        liability_rows,
    )

    # ------------------------------------------------------------------
    # currencies (distractor)
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO currencies VALUES (?, ?, ?);",
        [
            ("USD", 1.0, "2024-01-01"),
            ("EUR", 1.09, "2024-01-01"),
            ("JPY", 0.0068, "2024-01-01"),
        ],
    )

    # ------------------------------------------------------------------
    # notes (distractor)
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO notes VALUES (?, ?, ?);",
        [
            (1, 1, "Company extended its credit facility in 2011."),
            (2, 2, "Visa launched new rewards program in 2010."),
            (3, 3, "AmEx reported higher charge-offs in 2009."),
        ],
    )

    con.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (fixed version)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite file path that will be created/overwritten.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(args.output)
    try:
        create_schema(con)
        populate_data(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
