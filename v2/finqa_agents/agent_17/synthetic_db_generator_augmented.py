"""synthetic_db_generator_augmented.py

Augmented synthetic database generator for the contractual–obligations
scenario.  This version purposefully splits the information that was stored
in a single table in the *baseline* generator into a small relational
schema, introduces a couple of decoy companies / obligation-categories and
adds an explicit *period dimension* so that the correct answer can only be
computed by first collecting multiple rows and then aggregating them.

Schema overview
===============
companies               company_id  INTEGER PK
                        name        TEXT UNIQUE NOT NULL

periods                 period_id   INTEGER PK
                        label       TEXT UNIQUE NOT NULL  -- «Fiscal 2019», …
                        sort_index  INTEGER NOT NULL      -- helps ordering

categories              category_id INTEGER PK
                        name        TEXT UNIQUE NOT NULL

category_payments       payment_id  INTEGER PK
                        company_id  INTEGER FK→companies
                        category_id INTEGER FK→categories
                        period_id   INTEGER FK→periods
                        amount      REAL NOT NULL         -- in millions

Only one company (“Acme Industries”) contains the *true* data copied from the
original table.  Two other companies with plausible-looking but irrelevant
numbers act as distractors.
"""

import argparse
import os
import sqlite3
from typing import List, Tuple

###############################################################################
#  Constants with the ground-truth figures                                    #
###############################################################################

TRUE_COMPANY = "Acme Industries"  # the fictitious company mirroring the report
OTHER_COMPANIES = [
    "Globex Corporation",  # random distractors with invented figures
    "Initech Limited",
]

# Periods are defined once and referenced via FK from the payments table.
PERIOD_DEFS: List[Tuple[int, str]] = [
    (1, "Fiscal 2019"),
    (2, "Fiscal 2020 & 2021"),
    (3, "Fiscal 2022 & 2023"),
    (4, "Thereafter"),
]

# Category names.
CATEGORY_NAMES: List[str] = [
    "Long-Term Debt excl. Capital Lease Obligations",
    "Operating Lease Obligations",
    "Capital Lease Obligations",
    "Purchase Obligations & Other",
    # a few decoys
    "Environmental Compliance Reserve",
    "Derivative Liabilities",
]

# Ground-truth payments for *Acme Industries* (in millions).
ACME_PAYMENTS = {
    "Long-Term Debt excl. Capital Lease Obligations": {
        "Fiscal 2019": 726.6,
        "Fiscal 2020 & 2021": 824.8,
        "Fiscal 2022 & 2023": 1351.0,
        "Thereafter": 3136.6,
    },
    "Operating Lease Obligations": {
        "Fiscal 2019": 132.1,
        "Fiscal 2020 & 2021": 199.9,
        "Fiscal 2022 & 2023": 118.4,
        "Thereafter": 165.4,
    },
    "Capital Lease Obligations": {
        "Fiscal 2019": 5.0,
        "Fiscal 2020 & 2021": 6.7,
        "Fiscal 2022 & 2023": 2.7,
        "Thereafter": 138.1,
    },
    "Purchase Obligations & Other": {
        "Fiscal 2019": 1676.6,
        "Fiscal 2020 & 2021": 224.1,
        "Fiscal 2022 & 2023": 114.9,
        "Thereafter": 194.9,
    },
}

# Helper used to generate dummy numbers for the decoy companies/categories.
_FAKE_SEQUENCE = [
    50.0,
    75.5,
    100.2,
    200.8,
    350.3,
    500.0,
]

def _fake_amount(i: int) -> float:
    """Return a deterministic pseudo-random amount based on *i*."""
    return _FAKE_SEQUENCE[i % len(_FAKE_SEQUENCE)] + (i * 3.141) % 20

###############################################################################
#  DB creation logic                                                          #
###############################################################################

def create_db(path: str) -> None:
    """Create the SQLite database *path* and populate it with data."""
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Schema
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE companies (
            company_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL
        );

        CREATE TABLE periods (
            period_id   INTEGER PRIMARY KEY,
            label       TEXT UNIQUE NOT NULL,
            sort_index  INTEGER NOT NULL
        );

        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL
        );

        CREATE TABLE category_payments (
            payment_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL REFERENCES companies(company_id),
            category_id INTEGER NOT NULL REFERENCES categories(category_id),
            period_id   INTEGER NOT NULL REFERENCES periods(period_id),
            amount      REAL    NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Static dictionaries (periods & categories)
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT INTO periods(period_id, label, sort_index) VALUES (?, ?, ?)",
        [(pid, label, idx) for idx, (pid, label) in enumerate(PERIOD_DEFS)],
    )

    cur.executemany(
        "INSERT INTO categories(name) VALUES (?)",
        [(name,) for name in CATEGORY_NAMES],
    )

    # ------------------------------------------------------------------
    # 3. Companies
    # ------------------------------------------------------------------
    cur.execute("INSERT INTO companies(name) VALUES (?)", (TRUE_COMPANY,))
    for other in OTHER_COMPANIES:
        cur.execute("INSERT INTO companies(name) VALUES (?)", (other,))

    # Helper maps – name → id
    cur.execute("SELECT name, company_id FROM companies")
    company_id_of = {n: i for n, i in cur.fetchall()}

    cur.execute("SELECT name, category_id FROM categories")
    category_id_of = {n: i for n, i in cur.fetchall()}

    period_id_of = {label: pid for pid, label in [(pid, lbl) for pid, lbl in PERIOD_DEFS]}

    # ------------------------------------------------------------------
    # 4. Insert ground-truth payments for Acme Industries
    # ------------------------------------------------------------------
    acme_id = company_id_of[TRUE_COMPANY]
    rows = []
    for cat_name, per_dict in ACME_PAYMENTS.items():
        cat_id = category_id_of[cat_name]
        for period_label, amount in per_dict.items():
            pid = period_id_of[period_label]
            rows.append((acme_id, cat_id, pid, amount))

    cur.executemany(
        """INSERT INTO category_payments(company_id, category_id, period_id, amount)
                VALUES (?, ?, ?, ?)""",
        rows,
    )

    # ------------------------------------------------------------------
    # 5. Add distractor data for the other companies / categories
    # ------------------------------------------------------------------
    fake_rows = []
    counter = 0
    for comp_name in OTHER_COMPANIES:
        comp_id = company_id_of[comp_name]
        for cat_name in CATEGORY_NAMES:
            cat_id = category_id_of[cat_name]
            for pid, _label in PERIOD_DEFS:
                fake_rows.append((
                    comp_id,
                    cat_id,
                    pid,
                    _fake_amount(counter),
                ))
                counter += 1

    cur.executemany(
        "INSERT INTO category_payments(company_id, category_id, period_id, amount)"
        " VALUES (?, ?, ?, ?)",
        fake_rows,
    )

    conn.commit()
    conn.close()

###############################################################################
#  CLI entry-point                                                            #
###############################################################################

def main() -> None:  # pragma: no cover – CLI only
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--db_path", help="Destination path of the SQLite file")
    parser.add_argument("--output", help="Alias for --db_path (kept for harness)")
    parser.add_argument("--overwrite", action="store_true", help="Remove existing DB if present")
    args = parser.parse_args()

    db_path = args.db_path or args.output or "synthetic_finance.db"
    if os.path.exists(db_path) and not args.overwrite:
        raise FileExistsError(
            f"Database '{db_path}' already exists. Use --overwrite to replace it."
        )

    create_db(db_path)
    print(f"Augmented synthetic database written to: {db_path}")


if __name__ == "__main__":  # pragma: no cover – CLI
    main()
