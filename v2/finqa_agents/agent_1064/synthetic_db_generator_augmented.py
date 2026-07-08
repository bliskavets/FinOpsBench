import argparse
import sqlite3
import os
from typing import List, Tuple

"""
This *augmented* database is intentionally more complex than the one
created in ``synthetic_db_generator.py``.  Instead of keeping the two
numbers that matter (total lease payments & interest amount) in a single
summary table, we model a small realistic data-schema covering multiple
companies and multiple lease agreements.  Only **one** particular lease
agreement – Entergy Louisiana’s sale-leaseback of Waterford 3 – contains
the figures needed to answer the target question, but several decoy
companies / leases are inserted as noise so that an agent must navigate
through the data using the provided abstractions (tools) rather than by
raw table scanning.

Schema overview
===============
companies
    id INTEGER  PK
    name TEXT   unique

lease_agreements
    id INTEGER  PK
    company_id  FK -> companies(id)
    asset_name  TEXT            -- e.g. "Waterford 3", "Grand Gulf"
    implicit_rate REAL          -- stored for realism but not needed

lease_payment_totals
    lease_id INTEGER  FK -> lease_agreements(id)
    total_amount_thousands INTEGER  -- overall future minimum payments

lease_payment_components
    lease_id INTEGER  FK -> lease_agreements(id)
    component_type TEXT            -- e.g. "interest", "principal"
    amount_thousands INTEGER

annual_lease_payments
    lease_id INTEGER  FK -> lease_agreements(id)
    year_label TEXT                 -- "2009", "2010", "years thereafter", …
    amount_thousands INTEGER        -- granular data (decoy)

Only two rows are *essential* for the question:
    (Waterford 3, component_type="interest", amount_thousands=73_512)
    (Waterford 3, total_amount_thousands=321_237)
Everything else is scaffolding or deliberate distraction.
"""

def _create_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE lease_agreements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            asset_name TEXT NOT NULL,
            implicit_rate REAL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

        CREATE TABLE lease_payment_totals (
            lease_id INTEGER NOT NULL,
            total_amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (lease_id) REFERENCES lease_agreements(id)
        );

        CREATE TABLE lease_payment_components (
            lease_id INTEGER NOT NULL,
            component_type TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (lease_id) REFERENCES lease_agreements(id)
        );

        CREATE TABLE annual_lease_payments (
            lease_id INTEGER NOT NULL,
            year_label TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (lease_id) REFERENCES lease_agreements(id)
        );
        """
    )


def _insert_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT INTO companies (name) VALUES (?);", (name,))
    return cur.lastrowid


def _insert_lease(
    cur: sqlite3.Cursor,
    company_id: int,
    asset_name: str,
    implicit_rate: float,
    total_and_components: Tuple[int, List[Tuple[str, int]]],
    annual_rows: List[Tuple[str, int]],
) -> None:
    # lease_agreements
    cur.execute(
        "INSERT INTO lease_agreements (company_id, asset_name, implicit_rate) VALUES (?, ?, ?);",
        (company_id, asset_name, implicit_rate),
    )
    lease_id = cur.lastrowid

    # lease_payment_totals
    total_amount_thousands = total_and_components[0]
    cur.execute(
        "INSERT INTO lease_payment_totals (lease_id, total_amount_thousands) VALUES (?, ?);",
        (lease_id, total_amount_thousands),
    )

    # lease_payment_components
    for component_type, amount in total_and_components[1]:
        cur.execute(
            "INSERT INTO lease_payment_components (lease_id, component_type, amount_thousands) VALUES (?, ?, ?);",
            (lease_id, component_type, amount),
        )

    # annual_lease_payments (granular schedule – mostly decoy information)
    for year_label, amt in annual_rows:
        cur.execute(
            "INSERT INTO annual_lease_payments (lease_id, year_label, amount_thousands) VALUES (?, ?, ?);",
            (lease_id, year_label, amt),
        )


def populate_data(cur: sqlite3.Cursor) -> None:
    """Populate the schema with one *true* lease (Waterford 3) plus a
    handful of unrelated leases to increase noise."""

    # 1) Real target company & lease -----------------------------------
    entergy_louisiana_id = _insert_company(cur, "Entergy Louisiana")

    waterford3_total = 321_237
    waterford3_interest = 73_512

    _insert_lease(
        cur,
        company_id=entergy_louisiana_id,
        asset_name="Waterford 3",
        implicit_rate=7.45,
        total_and_components=(
            waterford3_total,
            [
                ("interest", waterford3_interest),
                ("principal", waterford3_total - waterford3_interest),
            ],
        ),
        annual_rows=[
            ("2009", 32_452),
            ("2010", 35_138),
            ("2011", 50_421),
            ("2012", 39_067),
            ("2013", 26_301),
            ("years thereafter", 137_858),
        ],
    )

    # 2) Decoy company & lease -----------------------------------------
    system_energy_id = _insert_company(cur, "System Energy")
    _insert_lease(
        cur,
        company_id=system_energy_id,
        asset_name="Grand Gulf",
        implicit_rate=6.10,
        total_and_components=(
            500_000,
            [
                ("interest", 210_000),
                ("principal", 290_000),
            ],
        ),
        annual_rows=[
            ("2009", 25_000),
            ("2010", 25_000),
            ("2011", 25_000),
            ("2012", 25_000),
            ("2013", 25_000),
            ("years thereafter", 375_000),
        ],
    )

    # 3) Another decoy company with two leases --------------------------
    generic_energy_id = _insert_company(cur, "Generic Power Corp")
    _insert_lease(
        cur,
        company_id=generic_energy_id,
        asset_name="Peaker Unit A",
        implicit_rate=5.5,
        total_and_components=(
            120_000,
            [
                ("interest", 20_000),
                ("principal", 100_000),
            ],
        ),
        annual_rows=[("2020", 12_000), ("2021", 12_000), ("years thereafter", 96_000)],
    )
    _insert_lease(
        cur,
        company_id=generic_energy_id,
        asset_name="Peaker Unit B",
        implicit_rate=5.9,
        total_and_components=(
            150_000,
            [
                ("interest", 30_000),
                ("principal", 120_000),
            ],
        ),
        annual_rows=[("2020", 15_000), ("2021", 15_000), ("years thereafter", 120_000)],
    )


def create_augmented_finance_db(db_path: str) -> None:
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance sqlite DB with multiple companies / lease agreements."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path of the sqlite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_finance_db(args.output)


if __name__ == "__main__":
    main()