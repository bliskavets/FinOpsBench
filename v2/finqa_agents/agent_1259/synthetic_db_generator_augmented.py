import argparse
import os
import random
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Augmented Synthetic DB Generator (step 5)
# ---------------------------------------------------------------------------
# Objective: build a noticeably more complex SQLite schema than in the base
# generator while keeping the answer to the target question discoverable.
# We introduce:
#   • A "companies" dimension so the agent must pick the correct company
#     (Citigroup) among distractors.
#   • A separate "obligation_types" lookup table.
#   • The fact table "obligation_amounts" linking company, obligation type
#     and year.
#   • Additional, irrelevant companies, obligation types and years to inflate
#     the search space.
# ---------------------------------------------------------------------------

# -----------------------------
# Schema definition helpers
# -----------------------------

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_types (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            category    TEXT,          -- e.g., "debt", "lease", etc.
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS obligation_amounts (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id         INTEGER NOT NULL,
            obligation_type_id INTEGER NOT NULL,
            year               INTEGER NOT NULL,
            amount             REAL    NOT NULL,   -- millions of USD
            FOREIGN KEY (company_id) REFERENCES companies(id),
            FOREIGN KEY (obligation_type_id) REFERENCES obligation_types(id)
        );
        """
    )

    con.commit()

# -----------------------------
# Data population helpers
# -----------------------------

CITIGROUP_OBLIGATIONS = {
    2009: {
        "long-term debt obligations": 88472.0,
        "operating lease obligations": 1470.0,
        "purchase obligations": 2214.0,
        "other liabilities": 38221.0,
        "total": 130377.0,
    },
    # Insert some additional years (with correct values for completeness)
    2010: {
        "long-term debt obligations": 41431.0,
        "operating lease obligations": 1328.0,
        "purchase obligations": 750.0,
        "other liabilities": 792.0,
        "total": 44301.0,
    },
}

# Random helper to fabricate data for the distractor companies

def _random_amount():
    return round(random.uniform(5000, 150000), 1)


def populate_data(con: sqlite3.Connection):
    cur = con.cursor()

    # 1. Companies
    companies = ["Citigroup", "Bank of Example", "FinanceCo", "GlobalCapital"]
    cur.executemany("INSERT OR IGNORE INTO companies(name) VALUES (?)", [(c,) for c in companies])

    # Fetch IDs back
    cur.execute("SELECT id, name FROM companies")
    company_ids = {name: cid for cid, name in cur.fetchall()}

    # 2. Obligation types (mix of relevant & irrelevant)
    obligation_type_defs = [
        ("long-term debt obligations", "debt", "Consolidated long-term borrowings"),
        ("operating lease obligations", "lease", "Future minimum payments on operating leases"),
        ("purchase obligations", "purchase", "Legally binding purchase commitments"),
        ("other liabilities", "other", "Accrued expenses and misc. liabilities"),
        ("total", "aggregate", "Sum of all contractual obligations for the period"),
        # Irrelevant to the answer but present as noise:
        ("short-term borrowings", "debt", "Notes maturing within 12 months"),
        ("capital lease obligations", "lease", "Capitalized lease commitments"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO obligation_types(name, category, description) VALUES (?,?,?)",
        obligation_type_defs,
    )

    # Fetch IDs back
    cur.execute("SELECT id, name FROM obligation_types")
    obligation_type_ids = {name: oid for oid, name in cur.fetchall()}

    # 3. Obligation amounts
    rows = []

    #   3a. Correct company with accurate data
    citigroup_id = company_ids["Citigroup"]
    for year, mapping in CITIGROUP_OBLIGATIONS.items():
        for ob_name, amount in mapping.items():
            rows.append(
                (
                    citigroup_id,
                    obligation_type_ids[ob_name],
                    year,
                    amount,
                )
            )

    #   3b. Distractor companies with synthetic/random data (including 2009)
    distractor_years = [2008, 2009, 2010, 2011]
    for comp in ("Bank of Example", "FinanceCo", "GlobalCapital"):
        cid = company_ids[comp]
        for year in distractor_years:
            for ob_name in obligation_type_ids.keys():
                # Spread some realistic-ish but irrelevant numbers
                rows.append((cid, obligation_type_ids[ob_name], year, _random_amount()))

    # Bulk insert
    cur.executemany(
        """
        INSERT INTO obligation_amounts (company_id, obligation_type_id, year, amount)
        VALUES (?,?,?,?)
        """,
        rows,
    )

    con.commit()

# -----------------------------
# Main entry point
# -----------------------------

def main(db_path: str):
    # Ensure directory exists so sqlite can create the file
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    # Remove any pre-existing DB to guarantee determinism
    if os.path.exists(db_path):
        os.remove(db_path)

    with sqlite3.connect(db_path) as con:
        create_schema(con)
        populate_data(con)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    main(args.output)
