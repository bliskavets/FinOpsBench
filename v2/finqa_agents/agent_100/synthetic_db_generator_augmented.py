import argparse
import os
import sqlite3
from datetime import date

"""synthetic_db_generator_augmented.py  – step-5 (augmented DB)

This script creates a *richer* SQLite data-set than the minimal one produced in
step-2.  The aim is to keep the factual figures that are necessary to answer
our target question (the ending gross unrecognised tax-benefit balances for
Skyworks Solutions, Inc. for FY-2011 and FY-2012) while surrounding them with
additional years, another company, and a more granular component-level schema.
This forces an agent to navigate a less obvious database layout.

Schema overview
────────────────
companies            – one row per company.
fiscal_years         – fiscal-year metadata (linked to companies).
tax_benefit_components
                     – granular movements and balances (amounts in *millions*
                       of USD).  There are multiple rows per fiscal year,
                       grouped by *component_type* (e.g. ‘increase_current’,
                       ‘balance_end’, etc.).

The *balance_end* component contains the year-end gross unrecognised tax
benefit total that the agent ultimately needs.
"""

# ────────────────────────────────────────────────────────────────────────────
# Helper
# ────────────────────────────────────────────────────────────────────────────

def _remove_if_exists(path: str):
    if os.path.exists(path):
        os.remove(path)


# ────────────────────────────────────────────────────────────────────────────
# Data to be inserted (hard-coded for determinism)
# ────────────────────────────────────────────────────────────────────────────

def seed_data(cur: sqlite3.Cursor):
    """Insert two companies, multiple fiscal years, and granular component rows."""

    # 1️⃣  Companies ---------------------------------------------------------
    companies = [
        (1, "Skyworks Solutions, Inc."),
        (2, "TechMakers Holdings Plc"),  # distractor company
    ]
    cur.executemany("INSERT INTO companies (company_id, name) VALUES (?, ?)", companies)

    # 2️⃣  Fiscal years ------------------------------------------------------
    fy_rows = []
    for company_id, years in [
        (1, [2010, 2011, 2012, 2013]),
        (2, [2011, 2012]),  # a couple of years for the distractor company
    ]:
        for yr in years:
            # For simplicity use calendar year boundaries (not material here).
            fy_rows.append(
                (
                    None,
                    company_id,
                    yr,
                    date(yr, 1, 1).isoformat(),
                    date(yr, 12, 31).isoformat(),
                )
            )
    cur.executemany(
        """
        INSERT INTO fiscal_years (fy_id, company_id, year, start_date, end_date)
        VALUES (?, ?, ?, ?, ?)
        """,
        fy_rows,
    )

    # Retrieve generated primary keys so that we can link components.
    cur.execute("SELECT fy_id, company_id, year FROM fiscal_years")
    id_map = {(row[1], row[2]): row[0] for row in cur.fetchall()}  # (company_id, year) -> fy_id

    # 3️⃣  Tax-benefit components -------------------------------------------
    # Helper to insert one component row.
    def add_component(fy_id: int, ctype: str, amount: float):
        cur.execute(
            """
            INSERT INTO tax_benefit_components (fy_id, component_type, amount_million)
            VALUES (?, ?, ?)
            """,
            (fy_id, ctype, amount),
        )

    # --- Skyworks (company_id = 1) ---
    #               FY2010 (some dummy figures – irrelevant to the answer)
    add_component(id_map[(1, 2010)], "balance_begin", 28.7)
    add_component(id_map[(1, 2010)], "increase_current", 4.2)
    add_component(id_map[(1, 2010)], "balance_end", 32.9)
    #               FY2011 – *important*: balance_end = 32.1
    add_component(id_map[(1, 2011)], "balance_begin", 32.9)
    add_component(id_map[(1, 2011)], "increase_prior", 0.8)
    add_component(id_map[(1, 2011)], "increase_current", 3.4)
    add_component(id_map[(1, 2011)], "decrease_settlement", -5.0)
    add_component(id_map[(1, 2011)], "balance_end", 32.1)  # ← figure we need
    #               FY2012 – *important*: balance_end = 52.4
    add_component(id_map[(1, 2012)], "balance_begin", 32.1)
    add_component(id_map[(1, 2012)], "increase_prior", 9.0)
    add_component(id_map[(1, 2012)], "increase_current", 11.3)
    add_component(id_map[(1, 2012)], "decrease_settlement", -2.0)
    add_component(id_map[(1, 2012)], "decrease_expiration", 0.0)
    add_component(id_map[(1, 2012)], "balance_end", 52.4)  # ← figure we need
    #               FY2013 (dummy distracting data)
    add_component(id_map[(1, 2013)], "balance_begin", 52.4)
    add_component(id_map[(1, 2013)], "increase_current", 4.5)
    add_component(id_map[(1, 2013)], "balance_end", 54.2)

    # --- TechMakers (company_id = 2) – entirely irrelevant but adds noise ---
    for yr, end_balance in [(2011, 15.6), (2012, 17.9)]:
        fy_id = id_map[(2, yr)]
        add_component(fy_id, "balance_begin", end_balance - 1.2)
        add_component(fy_id, "increase_current", 1.2)
        add_component(fy_id, "balance_end", end_balance)


# ────────────────────────────────────────────────────────────────────────────
# Main entry-point
# ────────────────────────────────────────────────────────────────────────────

def create_db(path: str):
    """Create the SQLite database at *path* and populate it with data."""

    _remove_if_exists(path)
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Enable foreign keys for integrity.
    cur.execute("PRAGMA foreign_keys = ON")

    # 1. companies
    cur.execute(
        """
        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY,
            name         TEXT NOT NULL UNIQUE
        )
        """
    )

    # 2. fiscal_years
    cur.execute(
        """
        CREATE TABLE fiscal_years (
            fy_id      INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            start_date TEXT,
            end_date   TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        )
        """
    )

    # 3. tax_benefit_components
    cur.execute(
        """
        CREATE TABLE tax_benefit_components (
            component_id    INTEGER PRIMARY KEY,
            fy_id           INTEGER NOT NULL,
            component_type  TEXT NOT NULL,
            amount_million  REAL NOT NULL,
            FOREIGN KEY (fy_id) REFERENCES fiscal_years(fy_id)
        )
        """
    )

    # Populate data.
    seed_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate the augmented synthetic finance SQLite database for the Skyworks scenario"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    create_db(args.output)


if __name__ == "__main__":
    main()
