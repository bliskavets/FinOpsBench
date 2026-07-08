import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic DB Generator – Augmented Version
# -----------------------------------------------------------------------------
# In this augmented version we significantly enrich the schema compared to the
# minimal database.  We introduce noise tables, extra companies, multiple
# payment categories, and a temporal dimension.  The core facts required to
# answer the task ("intra-system bill rerun" payments for four Entergy
# companies) are still present, but they are now buried inside a much larger
# dataset.
# -----------------------------------------------------------------------------

RNG = random.Random(42)  # deterministic noise for reproducibility

# -----------------------------------------------------------------------------
# Helper utilities
# -----------------------------------------------------------------------------

def random_date(start: date, end: date) -> date:
    """Return a random date between *start* and *end* (inclusive)."""
    delta_days = (end - start).days
    return start + timedelta(days=RNG.randint(0, delta_days))


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Companies master table --------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name   TEXT UNIQUE NOT NULL,
            region         TEXT,
            start_date     DATE,
            end_date       DATE,
            is_active      INTEGER DEFAULT 1            -- 1 = active, 0 = withdrawn
        )
        """
    )

    # Payment categories dictionary ------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS payment_categories (
            category_code  TEXT PRIMARY KEY,
            description    TEXT
        )
        """
    )

    # Payments fact table -----------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS payments (
            payment_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id     INTEGER REFERENCES companies(company_id),
            category_code  TEXT REFERENCES payment_categories(category_code),
            amount_million REAL,
            effective_date DATE,
            notes          TEXT
        )
        """
    )

    # A decoy table to increase schema noise ---------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fuel_contracts (
            contract_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id     INTEGER REFERENCES companies(company_id),
            supplier       TEXT,
            start_date     DATE,
            end_date       DATE,
            volume_kt      REAL,
            price_per_t    REAL
        )
        """
    )

    conn.commit()


def populate_dictionaries(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    categories = [
        ("INTRA_SYS", "Intra-system bill rerun allocation"),
        ("FUEL_ADJ", "Fuel adjustment clause true-up"),
        ("MISO_UPL", "MISO market uplift"),
        ("CAPEX_RE", "Capital expenditure reimbursement"),
        ("TAX_REB", "Tax rebate allocation"),
        ("MISC_INC", "Miscellaneous income/expense"),
    ]
    cur.executemany("INSERT OR IGNORE INTO payment_categories VALUES (?, ?)", categories)
    conn.commit()


def populate_companies(conn: sqlite3.Connection) -> dict:
    """Insert companies and return mapping name -> id."""
    cur = conn.cursor()

    companies = [
        ("Entergy Louisiana", "LA"),
        ("Entergy Mississippi", "MS"),
        ("Entergy New Orleans", "LA"),
        ("Entergy Texas", "TX"),
        # Noise / distractor companies --------------------------------------
        ("Entergy Arkansas", "AR"),
        ("Entergy Gulf States", "TX"),
        ("Entergy Nuclear", "NY"),
        ("Louisiana Energy Cooperative", "LA"),
        ("Magnolia Power LLC", "MS"),
    ]

    today = date.today()
    far_past = date(1990, 1, 1)

    for name, region in companies:
        cur.execute(
            """
            INSERT OR IGNORE INTO companies (company_name, region, start_date, end_date, is_active)
            VALUES (?, ?, ?, NULL, 1)
            """,
            (name, region, far_past),
        )

    conn.commit()

    # Build mapping -----------------------------------------------------------
    cur.execute("SELECT company_id, company_name FROM companies")
    return {row[1]: row[0] for row in cur.fetchall()}


def insert_core_intra_system_payments(conn: sqlite3.Connection, company_ids: dict) -> None:
    """Insert the key payment figures that the task ultimately relies on."""
    cur = conn.cursor()

    core_data = [
        ("Entergy Louisiana", -6.3),
        ("Entergy Mississippi", 4.0),
        ("Entergy New Orleans", 0.4),
        ("Entergy Texas", 1.9),
    ]

    effective_date = date(2015, 11, 30)

    for company, amount in core_data:
        cur.execute(
            """
            INSERT INTO payments (company_id, category_code, amount_million, effective_date, notes)
            VALUES (?, 'INTRA_SYS', ?, ?, 'Core scenario value')
            """,
            (company_ids[company], amount, effective_date),
        )

    conn.commit()


def insert_noise_payments(conn: sqlite3.Connection, company_ids: dict) -> None:
    cur = conn.cursor()

    category_codes = ["FUEL_ADJ", "MISO_UPL", "CAPEX_RE", "TAX_REB", "MISC_INC"]

    start_date = date(2010, 1, 1)
    end_date = date(2022, 12, 31)

    for company_name, company_id in company_ids.items():
        # Insert 10 random payments per company --------------------------------
        for _ in range(10):
            cat = RNG.choice(category_codes)
            # Random amount between -15 and 15 (millions), skewed to small values
            amount = round(RNG.uniform(-15, 15), 2)
            eff_date = random_date(start_date, end_date)
            cur.execute(
                """
                INSERT INTO payments (company_id, category_code, amount_million, effective_date, notes)
                VALUES (?, ?, ?, ?, 'Noise record')
                """,
                (company_id, cat, amount, eff_date),
            )

    conn.commit()


def insert_noise_fuel_contracts(conn: sqlite3.Connection, company_ids: dict) -> None:
    cur = conn.cursor()

    suppliers = ["Peabody Coal", "Arch Resources", "ConocoPhillips", "Shell Energy"]

    for company_id in company_ids.values():
        for _ in range(3):
            sup = RNG.choice(suppliers)
            start_d = random_date(date(2005, 1, 1), date(2015, 1, 1))
            end_d = start_d + timedelta(days=RNG.randint(365, 365 * 5))
            volume = round(RNG.uniform(100, 500), 1)  # in kilo-tons
            price = round(RNG.uniform(25, 70), 2)     # $/t
            cur.execute(
                """
                INSERT INTO fuel_contracts (company_id, supplier, start_date, end_date, volume_kt, price_per_t)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (company_id, sup, start_d, end_d, volume, price),
            )

    conn.commit()

# -----------------------------------------------------------------------------
# Main entry point
# -----------------------------------------------------------------------------

def main(output_path: Path):
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(str(output_path)) as conn:
        # Enable foreign keys for referential integrity
        conn.execute("PRAGMA foreign_keys = ON")

        create_schema(conn)
        populate_dictionaries(conn)
        company_ids = populate_companies(conn)
        insert_core_intra_system_payments(conn, company_ids)
        insert_noise_payments(conn, company_ids)
        insert_noise_fuel_contracts(conn, company_ids)

    print(f"Augmented synthetic finance database created at {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database for the Entergy payments scenario.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Destination SQLite file.",
    )
    args = parser.parse_args()
    main(args.output)
