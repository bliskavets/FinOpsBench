import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Augmented (noise-rich) version of the synthetic sqlite database for the
operating-lease scenario.

The only change compared with the *minimal* database is the introduction of
additional (irrelevant) tables / rows so that a reasoning agent needs to take
more hops before it can surface the key numbers.  **The ground-truth figures
required to answer the target question are preserved**.

Fixes vs previous iteration
===========================
• rental_expense_quarterly: INSERT statement now contains *four* placeholders
  matching the actual table definition (company_id, fiscal_year, fiscal_quarter,
  expense_millions).
"""


# ---------------------------------------------------------------------------
# Database-creation routine
# ---------------------------------------------------------------------------

def build_augmented_db(db_path: Path) -> None:
    """Create (or replace) the augmented sqlite database on *db_path*."""

    if db_path.exists():
        db_path.unlink()  # start fresh every run so content is deterministic

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. companies – small dimension table
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            company_id  INTEGER PRIMARY KEY,
            company_name TEXT NOT NULL
        )
        """
    )
    cur.executemany(
        "INSERT INTO companies (company_id, company_name) VALUES (?, ?)",
        [
            (1, "Analog Devices, Inc."),         # <-- our target company
            (2, "Fictional Semiconductors LLC"),  # decoy
            (3, "ACME Holdings"),                # decoy
        ],
    )

    # ------------------------------------------------------------------
    # 2. rental_expenses (historical, annual, millions USD)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE rental_expenses (
            company_id     INTEGER NOT NULL,
            fiscal_year    INTEGER NOT NULL,
            expense_millions REAL NOT NULL,
            PRIMARY KEY (company_id, fiscal_year),
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        )
        """
    )
    cur.executemany(
        "INSERT INTO rental_expenses VALUES (?,?,?)",
        [
            # Target company
            (1, 2017, 58.8),
            (1, 2018, 84.9),
            (1, 2019, 92.3),  # value required for the final answer
            # Noise rows – other companies
            (2, 2019, 40.1),
            (3, 2019, 120.0),
        ],
    )

    # ------------------------------------------------------------------
    # 3. rental_expense_quarterly – noisy breakdown (not required)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE rental_expense_quarterly (
            company_id      INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            fiscal_quarter  INTEGER NOT NULL,  -- 1-4
            expense_millions REAL NOT NULL,
            PRIMARY KEY (company_id, fiscal_year, fiscal_quarter)
        )
        """
    )
    # Quarterly split for FY-2019 (sums to 92.3)
    cur.executemany(
        "INSERT INTO rental_expense_quarterly VALUES (?,?,?,?)",  # 4 placeholders – FIXED
        [
            (1, 2019, 1, 22.8),
            (1, 2019, 2, 23.0),
            (1, 2019, 3, 23.2),
            (1, 2019, 4, 23.3),
        ],
    )

    # ------------------------------------------------------------------
    # 4. lease_type_metadata – simple lookup table
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE lease_type_metadata (
            lease_type  TEXT PRIMARY KEY,
            description TEXT
        )
        """
    )
    cur.executemany(
        "INSERT INTO lease_type_metadata VALUES (?, ?)",
        [
            ("real_estate", "Leases for offices, manufacturing and retail locations"),
            ("equipment", "Manufacturing and test equipment leases"),
            ("vehicles", "Fleet and company car leases"),
        ],
    )

    # ------------------------------------------------------------------
    # 5. future_minimum_payments_split – commitments split by lease_type
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE future_minimum_payments_split (
            company_id      INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            lease_type      TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL,
            PRIMARY KEY (company_id, fiscal_year, lease_type),
            FOREIGN KEY (company_id) REFERENCES companies(company_id),
            FOREIGN KEY (lease_type) REFERENCES lease_type_metadata(lease_type)
        )
        """
    )

    # Helper to insert rows for a specific fiscal year / company
    def _insert_split_rows(company_id: int, fiscal_year: int, real_estate: int, equipment: int, vehicles: int):
        cur.executemany(
            "INSERT INTO future_minimum_payments_split VALUES (?,?,?,?)",
            [
                (company_id, fiscal_year, "real_estate", real_estate),
                (company_id, fiscal_year, "equipment", equipment),
                (company_id, fiscal_year, "vehicles", vehicles),
            ],
        )

    # Target company (id=1) – totals mirror the minimal DB for 2020-2023.
    _insert_split_rows(1, 2020, 50000, 24789, 5000)   # 79,789
    _insert_split_rows(1, 2021, 42000, 20993, 5000)   # 67,993
    _insert_split_rows(1, 2022, 25000, 12338, 3000)   # 40,338
    _insert_split_rows(1, 2023, 24000, 10673, 3000)   # 37,673
    _insert_split_rows(1, 2024, 21000, 8757, 3000)    # 32,757  (rounded to match minimal DB)

    # Decoy companies – 2020 only
    _insert_split_rows(2, 2020, 60000, 15000, 3000)
    _insert_split_rows(3, 2020, 30000, 20000, 10000)

    # Finalise
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Generate the augmented sqlite database (default path: synthetic_finance.db)."""
    parser = argparse.ArgumentParser(description="Generate augmented synthetic sqlite DB for the finance scenario")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite DB will be written",
    )
    args = parser.parse_args()

    build_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()