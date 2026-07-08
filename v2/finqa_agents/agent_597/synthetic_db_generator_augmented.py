import argparse
import sqlite3
from pathlib import Path
import random

"""
Augmented synthetic-database generator.
The schema models three different airlines to make the environment noisier.
For each company we create one row per (bucket, component_type) pair so that
an agent has to aggregate several rows in order to arrive at the bucket
amount.  Only the rows that belong to the company named "American Airlines
Group" are useful for the answer.
"""

DB_FILE = "synthetic_finance.db"

COMPANIES = [
    (1, "American Airlines Group"),
    (2, "Delta Air Lines"),
    (3, "United Airlines"),
]

# Bucket labels that appear in the disclosure
BUCKETS = [
    "2016",
    "2017",
    "2018",
    "2019",
    "2020",
    "2021 and thereafter",
    "total",
]

# Ground-truth maturity schedule for American Airlines Group (in millions)
AAG_MATURITIES = {
    "2016": 2266.0,
    "2017": 1598.0,
    "2018": 2134.0,
    "2019": 3378.0,
    "2020": 3587.0,
    "2021 and thereafter": 7844.0,
    "total": 20807.0,
}

# Fabricate numbers for the two decoy companies – intentionally different
# from AAG to add noise to the environment.
random.seed(42)  # deterministic pseudo-random values

def _generate_decoy_amount(base: float) -> float:
    """Return a randomised amount close to a supplied *base* value."""
    # ±20 % variation
    factor = random.uniform(0.8, 1.2)
    return round(base * factor, 2)

decoy_maturities = {
    2: {bucket: _generate_decoy_amount(AAG_MATURITIES[bucket]) for bucket in BUCKETS},
    3: {bucket: _generate_decoy_amount(AAG_MATURITIES[bucket]) for bucket in BUCKETS},
}

# ---------------------------------------------------------------------------
# Database construction helpers
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop old objects for idempotency.
    cur.executescript(
        """
        DROP TABLE IF EXISTS maturity_components;
        DROP TABLE IF EXISTS year_buckets;
        DROP TABLE IF EXISTS companies;
        """
    )

    # Create tables.
    cur.execute(
        """
        CREATE TABLE companies (
            company_id INTEGER PRIMARY KEY,
            company_name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE year_buckets (
            bucket_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            bucket_label TEXT NOT NULL,
            UNIQUE(company_id, bucket_label),
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE maturity_components (
            component_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            bucket_id      INTEGER NOT NULL,
            component_type TEXT NOT NULL,            -- e.g. 'debt' / 'lease'
            amount         REAL NOT NULL,            -- in millions
            FOREIGN KEY(bucket_id) REFERENCES year_buckets(bucket_id)
        );
        """
    )

    # Populate companies table.
    cur.executemany("INSERT INTO companies (company_id, company_name) VALUES (?, ?)", COMPANIES)

    # Helper to insert bucket rows and their component rows.
    def insert_company_schedule(company_id: int, schedule: dict):
        for bucket_label, bucket_total in schedule.items():
            # Insert the bucket row and obtain its ID.
            cur.execute(
                "INSERT INTO year_buckets (company_id, bucket_label) VALUES (?, ?)",
                (company_id, bucket_label),
            )
            bucket_id = cur.lastrowid

            # Split total 90 % debt / 10 % lease (rounded to two decimals).
            debt_amount = round(bucket_total * 0.9, 2)
            lease_amount = round(bucket_total - debt_amount, 2)  # ensure exact sum
            cur.executemany(
                "INSERT INTO maturity_components (bucket_id, component_type, amount) VALUES (?, ?, ?)",
                [
                    (bucket_id, "debt", debt_amount),
                    (bucket_id, "lease", lease_amount),
                ],
            )

    # Insert schedules for all three companies.
    insert_company_schedule(1, AAG_MATURITIES)
    insert_company_schedule(2, decoy_maturities[2])
    insert_company_schedule(3, decoy_maturities[3])

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output", default=DB_FILE, help="Path where the SQLite DB will be created (default: synthetic_finance.db)"
    )
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()