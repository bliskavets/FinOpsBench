import argparse
import sqlite3
import os
import random
from typing import List, Tuple, Dict

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a significantly more complex SQLite database than the minimal version
so that an agent must perform additional reasoning hops (e.g. filtering by
company *and* by debt-category) to obtain the numbers required to answer the
question.

Schema (all primary-key columns are implicit INTEGER AUTOINCREMENT):

1. companies
   id         INTEGER  PRIMARY KEY
   name       TEXT

2. debt_categories
   id         INTEGER  PRIMARY KEY
   description TEXT              -- e.g. "Long-term Maturity", "Lease Obligations"

3. debt_records
   id              INTEGER PRIMARY KEY
   company_id      INTEGER  REFERENCES companies(id)
   category_id     INTEGER  REFERENCES debt_categories(id)
   fiscal_year     INTEGER              -- 4-digit year
   amount_thousands INTEGER             -- stored in thousands of dollars
   notes           TEXT

The target information needed for the Entergy question is contained in
`debt_records` rows where company.name = "Entergy" AND
category.description = "Long-term Maturity" for fiscal years 2009–2013.

To increase difficulty, the generator also inserts:
  • Debt records for other companies (irrelevant noise)
  • Other debt categories for Entergy (e.g. "Lease Obligations")
  • Additional years outside the 2009–2013 range
  • Random extra rows duplicating some values to tempt an agent to pick the
    wrong record if it fails to apply all filters.

Despite the noise, the *only* correct path to the desired answer still requires
isolating the Entergy/Long-term Maturity amounts for 2011 and 2012.

Running this script multiple times produces deterministic data for the core
records but randomises the distracting noise.
"""

DB_DEFAULT_NAME = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Core deterministic data needed for the question
# ---------------------------------------------------------------------------
ENTERY_DEBT_MATURITIES: List[Tuple[int, int]] = [
    (2009, 516_019),
    (2010, 763_036),
    (2011, 897_367),
    (2012, 3_625_459),
    (2013, 579_461),
]

# ---------------------------------------------------------------------------
# Helper functions to populate random but irrelevant noise data.
# ---------------------------------------------------------------------------
OTHER_COMPANIES = [
    "Globex Corp", "Initech", "Soylent Industries", "Umbrella Corp",
    "Wonka Industries", "Stark Enterprises", "Wayne Holdings"
]

OTHER_CATEGORIES = [
    "Lease Obligations", "Environmental Bonds", "Short-term Notes",
    "Commercial Paper", "Pension Liabilities"
]

def generate_noise_records(existing_company_ids: Dict[str, int],
                           category_ids: Dict[str, int],
                           years: List[int]) -> List[Tuple[int, int, int, int, str]]:
    """Return a list of tuples conforming to debt_records columns where
    each tuple represents a random, irrelevant debt record."""
    records = []
    rng = random.Random(42)  # deterministic noise for reproducibility

    # Add noise for other companies across several categories/years
    for comp in OTHER_COMPANIES:
        comp_id = existing_company_ids.setdefault(comp, None)
        if comp_id is None:
            # Assign a temporary negative ID – will be remapped after insertion
            existing_company_ids[comp] = comp_id = -(len(existing_company_ids) + 1)
        for cat in OTHER_CATEGORIES:
            cat_id = category_ids[cat]
            for year in years:
                # 5% chance to skip a particular (company, cat, year) combination
                if rng.random() < 0.05:
                    continue
                amount = rng.randint(50_000, 5_000_000)
                records.append((comp_id, cat_id, year, amount,
                                f"Synthetic noise record for {comp} {cat} {year}"))

    # Extra redundant rows for Entergy but *wrong* categories to mislead
    for cat in OTHER_CATEGORIES:
        cat_id = category_ids[cat]
        for year, _ in ENTERY_DEBT_MATURITIES:
            amount = rng.randint(100_000, 4_000_000)
            records.append((existing_company_ids["Entergy"], cat_id, year, amount,
                            "Irrelevant category for Entergy"))

    # Duplicate long-term maturity rows for Entergy with slight variations in notes
    # but identical amounts (tempting yet harmless duplicates)
    for year, amt in ENTERY_DEBT_MATURITIES:
        records.append((existing_company_ids["Entergy"], category_ids["Long-term Maturity"],
                        year, amt, "Duplicate informational row – do not aggregate twice"))

    return records

# ---------------------------------------------------------------------------
# Database creation logic
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    # Delete existing DB so repeated runs are clean.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE companies (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        );

        CREATE TABLE debt_categories (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT UNIQUE
        );

        CREATE TABLE debt_records (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id        INTEGER REFERENCES companies(id),
            category_id       INTEGER REFERENCES debt_categories(id),
            fiscal_year       INTEGER,
            amount_thousands  INTEGER,
            notes             TEXT
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Populate reference tables (companies & categories)
    # ------------------------------------------------------------------
    # Core company – Entergy
    cur.execute("INSERT INTO companies (name) VALUES (?)", ("Entergy",))
    entergy_id = cur.lastrowid

    # Add placeholder rows for other companies (actual names later via noise gen)
    for comp in OTHER_COMPANIES:
        cur.execute("INSERT OR IGNORE INTO companies (name) VALUES (?)", (comp,))

    # Map company names to IDs
    cur.execute("SELECT id, name FROM companies")
    company_id_map = {name: cid for cid, name in cur.fetchall()}

    # Debt categories (at least two)
    all_categories = ["Long-term Maturity"] + OTHER_CATEGORIES
    for cat in all_categories:
        cur.execute("INSERT OR IGNORE INTO debt_categories (description) VALUES (?)", (cat,))

    cur.execute("SELECT id, description FROM debt_categories")
    category_id_map = {desc: cid for cid, desc in cur.fetchall()}

    # ------------------------------------------------------------------
    # 3. Insert the *required* deterministic debt records for Entergy
    # ------------------------------------------------------------------
    required_rows = [
        (entergy_id, category_id_map["Long-term Maturity"], year, amt,
         "Core long-term maturity figure from SEC filing")
        for year, amt in ENTERY_DEBT_MATURITIES
    ]
    cur.executemany(
        """INSERT INTO debt_records (
                company_id, category_id, fiscal_year, amount_thousands, notes)
             VALUES (?, ?, ?, ?, ?)""",
        required_rows,
    )

    # ------------------------------------------------------------------
    # 4. Insert a variety of noise records
    # ------------------------------------------------------------------
    noise_years = list(range(2005, 2016))
    noise_rows = generate_noise_records(company_id_map, category_id_map, noise_years)

    # Now, for any negative IDs in noise_rows (placeholder company IDs), insert
    # those companies and remap the IDs to real ones.
    placeholder_names = [name for name, cid in company_id_map.items() if cid < 0]
    for name in placeholder_names:
        cur.execute("INSERT INTO companies (name) VALUES (?)", (name,))
        real_id = cur.lastrowid
        company_id_map[name] = real_id

    # Remap noise rows to real company IDs
    def remap(row: Tuple[int, int, int, int, str]):
        comp_id, cat_id, yr, amt, note = row
        if comp_id < 0:  # placeholder
            # Need the *absolute* value mapping is not reliable, use name lookup
            raise RuntimeError("Unexpected negative company ID after remap phase.")
        return (comp_id, cat_id, yr, amt, note)

    remapped_noise = [remap(r) for r in noise_rows]

    cur.executemany(
        "INSERT INTO debt_records (company_id, category_id, fiscal_year, amount_thousands, notes)\n         VALUES (?, ?, ?, ?, ?)",
        remapped_noise,
    )

    # ------------------------------------------------------------------
    # 5. Commit & close
    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument("--output", default=DB_DEFAULT_NAME, help="Output path for the SQLite DB file.")
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
