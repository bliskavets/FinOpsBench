import argparse
import sqlite3
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds a **richer / harder** SQLite database for the “Entergy
Louisiana – Waterford 3 sale-leaseback” task.  
The DB now contains several tables, multiple companies and multiple lease
records so that an agent must travel a longer (multi-hop) path in order to
retrieve the two numbers that matter:
    • total_future_minimum ( 472 429 – in thousands )
    • interest component       ( 209 895 – in thousands )
All other rows & entities are *noise* that may distract a less careful agent.
"""

###############################################################################
# Helper functions – keep them private to avoid polluting the toolspace later #
###############################################################################

def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create all tables necessary for the augmented environment."""

    # Companies participating in lease transactions
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL UNIQUE
        )
        """
    )

    # Individual leases (one company can have many leases)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS leases (
            lease_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL REFERENCES companies(company_id),
            lease_name      TEXT NOT NULL,
            lease_term_yrs  REAL,
            implicit_rate   REAL
        )
        """
    )

    # Aggregate (total) payment figures per lease
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_payment_totals (
            lease_id                     INTEGER PRIMARY KEY REFERENCES leases(lease_id),
            total_future_minimum         INTEGER,  -- in thousands of USD
            present_value_minimum        INTEGER   -- present value, thousands
        )
        """
    )

    # Decomposition of totals into components – e.g. interest vs principal
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_payment_components (
            lease_id        INTEGER NOT NULL REFERENCES leases(lease_id),
            component_type  TEXT    NOT NULL,                -- e.g. 'interest'
            amount_thousand INTEGER NOT NULL,                -- in thousands
            PRIMARY KEY (lease_id, component_type)
        )
        """
    )

    # Optional detailed schedule – mostly noise for this task
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_payment_schedule (
            lease_id     INTEGER NOT NULL REFERENCES leases(lease_id),
            year_label   TEXT    NOT NULL,                   -- e.g. '2004', 'years thereafter'
            amount_thousand INTEGER NOT NULL,
            PRIMARY KEY (lease_id, year_label)
        )
        """
    )


def _insert_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT INTO companies(name) VALUES (?)", (name,))
    return cur.lastrowid


def _insert_lease(
    cur: sqlite3.Cursor,
    company_id: int,
    lease_name: str,
    term_years: float,
    implicit_rate: float,
    total_future_min: int,
    present_value: int,
    interest_component: int,
    yearly_schedule: list,
):
    """Insert a fully-fledged lease with all related rows."""
    # leases table
    cur.execute(
        """
        INSERT INTO leases (company_id, lease_name, lease_term_yrs, implicit_rate)
        VALUES (?,?,?,?)
        """,
        (company_id, lease_name, term_years, implicit_rate),
    )
    lease_id = cur.lastrowid

    # totals
    cur.execute(
        """
        INSERT INTO lease_payment_totals
              (lease_id, total_future_minimum, present_value_minimum)
        VALUES (?,?,?)
        """,
        (lease_id, total_future_min, present_value),
    )

    # components (interest + principal)
    principal = total_future_min - interest_component
    cur.executemany(
        """
        INSERT INTO lease_payment_components (lease_id, component_type, amount_thousand)
        VALUES (?,?,?)
        """,
        [
            (lease_id, "interest", interest_component),
            (lease_id, "principal", principal),
        ],
    )

    # schedule – whatever was supplied by caller
    cur.executemany(
        """
        INSERT INTO lease_payment_schedule (lease_id, year_label, amount_thousand)
        VALUES (?,?,?)
        """,
        [(lease_id, y, amt) for y, amt in yearly_schedule],
    )

    return lease_id


###############################################################################
# Main builder – called from CLI                                                       #
###############################################################################

def build_augmented_database(db_path: str = "synthetic_finance.db") -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1.  Schema
    # ---------------------------------------------------------------------
    _create_schema(cur)

    # ---------------------------------------------------------------------
    # 2.  Ground-truth company & lease (Entergy Louisiana / Waterford 3)
    # ---------------------------------------------------------------------
    entergy_id = _insert_company(cur, "Entergy Louisiana")

    _insert_lease(
        cur,
        company_id=entergy_id,
        lease_name="Waterford 3 sale and leaseback",
        term_years=28,
        implicit_rate=7.45,
        total_future_min=472_429,
        present_value=262_534,
        interest_component=209_895,
        yearly_schedule=[
            ("2004", 31_739),
            ("2005", 14_554),
            ("2006", 18_262),
            ("2007", 18_754),
            ("2008", 22_606),
            ("years thereafter", 366_514),
        ],
    )

    # Add a **decoy** lease for the same company – numbers *do not* matter
    _insert_lease(
        cur,
        company_id=entergy_id,
        lease_name="River Bend energy purchase agreement",
        term_years=15,
        implicit_rate=6.10,
        total_future_min=123_000,
        present_value=90_000,
        interest_component=33_000,
        yearly_schedule=[(str(yr), random.randint(4_000, 10_000)) for yr in range(2004, 2010)],
    )

    # ---------------------------------------------------------------------
    # 3.  Additional *noise* companies & leases to raise difficulty
    # ---------------------------------------------------------------------
    noise_companies = [
        ("System Energy", "Grand Gulf 1 lease"),
        ("Dummy Corp A", "Headquarters sale-leaseback"),
        ("Sample Holdings", "Fleet vehicle operating lease"),
    ]

    for company_name, lease_name in noise_companies:
        cid = _insert_company(cur, company_name)
        total = random.randint(200_000, 800_000)
        interest = random.randint(int(total * 0.3), int(total * 0.6))
        pv = total - interest
        term = random.choice([10, 15, 20, 25, 30])
        rate = round(random.uniform(4.0, 9.0), 2)
        _insert_lease(
            cur,
            company_id=cid,
            lease_name=lease_name,
            term_years=term,
            implicit_rate=rate,
            total_future_min=total,
            present_value=pv,
            interest_component=interest,
            yearly_schedule=[(str(year), random.randint(5_000, 25_000)) for year in range(2004, 2015)],
        )

    # ---------------------------------------------------------------------
    # Commit & close
    # ---------------------------------------------------------------------
    conn.commit()
    conn.close()


###############################################################################
# CLI wrapper                                                                   #
###############################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be written",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
