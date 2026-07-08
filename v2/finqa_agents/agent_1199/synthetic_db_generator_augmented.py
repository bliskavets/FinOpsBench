import argparse
import sqlite3
import os
import random

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a *richer* SQLite database that contains all information required to
answer the lease-payment percentage question **plus** a variety of extra
tables/rows intended to increase the overall complexity of the environment.

Schema (only the pieces relevant to the answer are shown here; several
unrelated tables are also created to act as distractors):

lease_periods
    period_id     INTEGER  PRIMARY KEY AUTOINCREMENT
    label         TEXT     UNIQUE                e.g. "2023 - thereafter"
    start_year    INTEGER                        first calendar year covered
    end_year      INTEGER                        last  calendar year covered (9999 = open-ended)

lease_payment_components
    component_id  INTEGER  PRIMARY KEY AUTOINCREMENT
    period_id     INTEGER  REFERENCES lease_periods(period_id)
    component_type TEXT                         e.g. "base_rent", "tax_escalation"
    amount_millions REAL

The *base_rent* component values match the numbers that appear in the 10-K
excerpt, thereby guaranteeing that the correct answer (39 %) is preserved when
one considers **only** that component_type.  Additional components and tables
are injected purely to mislead naïve agents.
"""

################################################################################
# Helper functions                                                               #
################################################################################

def _reset_db(db_path: str):
    """Delete an existing DB at *db_path* (if any) so that generation is idempotent."""
    if os.path.exists(db_path):
        os.remove(db_path)


def _connect(db_path: str) -> sqlite3.Connection:
    return sqlite3.connect(db_path)


################################################################################
# Schema creation                                                                #
################################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Core tables used by the tools
    cur.execute(
        """
        CREATE TABLE lease_periods (
            period_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            label       TEXT    UNIQUE NOT NULL,
            start_year  INTEGER NOT NULL,
            end_year    INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE lease_payment_components (
            component_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id       INTEGER NOT NULL,
            component_type  TEXT    NOT NULL,
            amount_millions REAL    NOT NULL,
            FOREIGN KEY (period_id) REFERENCES lease_periods(period_id)
        );
        """
    )

    # --------------------------------------------------------------
    # Distractor tables (not used by the official solution)
    # --------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE lending_commitments (
            commitment_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            borrower_grade TEXT,
            commitment_type TEXT,
            notional_millions REAL,
            loss_protection_pct REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE warehouse_financing (
            wf_id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_type TEXT,
            outstanding_millions REAL,
            haircut_pct REAL
        );
        """
    )

    conn.commit()


################################################################################
# Data population                                                               #
################################################################################

def populate_lease_data(conn: sqlite3.Connection):
    """Populate lease periods plus *multiple* component rows per period."""
    cur = conn.cursor()

    # ---------------
    # Lease periods
    # ---------------
    lease_rows = [
        ("2018", 2018, 2018),
        ("2019", 2019, 2019),
        ("2020", 2020, 2020),
        ("2021", 2021, 2021),
        ("2022", 2022, 2022),
        ("2023 - thereafter", 2023, 9999),
        # Add a completely unrelated historical bucket to mislead
        ("2012 – 2017 (expired)", 2012, 2017),
    ]
    cur.executemany(
        "INSERT INTO lease_periods(label, start_year, end_year) VALUES (?,?,?);",
        lease_rows,
    )

    # Map period label -> period_id for FK insertion
    cur.execute("SELECT period_id, label FROM lease_periods;")
    id_lookup = {label: pid for pid, label in cur.fetchall()}

    # ----------------------------
    # Base-rent (primary component)
    # ----------------------------
    base_rent_amounts = {
        "2018": 299,
        "2019": 282,
        "2020": 262,
        "2021": 205,
        "2022": 145,
        "2023 - thereafter": 771,
        # The historical bucket has no base-rent going forward (0)
        "2012 – 2017 (expired)": 0,
    }

    component_rows = []
    for label, amount in base_rent_amounts.items():
        component_rows.append(
            (id_lookup[label], "base_rent", float(amount))
        )

    # ---------------------------------------
    # Extra component: tax escalation clause
    # ---------------------------------------
    random.seed(42)  # deterministic noise
    for label in base_rent_amounts:
        # Skip historical bucket
        if label == "2012 – 2017 (expired)":
            continue
        # Generate a small random tax-escalation (1–5 % of base rent)
        escalator = round(base_rent_amounts[label] * random.uniform(0.01, 0.05), 2)
        component_rows.append(
            (id_lookup[label], "tax_escalation", escalator)
        )

    # Bulk insert all component rows
    cur.executemany(
        """
        INSERT INTO lease_payment_components(period_id, component_type, amount_millions)
        VALUES (?,?,?);
        """,
        component_rows,
    )

    conn.commit()


def populate_distractor_tables(conn: sqlite3.Connection):
    """Populate the additional, *irrelevant* tables with synthetic noise."""
    cur = conn.cursor()

    # lending_commitments — inject 10 random rows
    for _ in range(10):
        borrower_grade = random.choice(["investment", "non-investment"])
        ctype = random.choice(["operating", "acquisition", "real-estate"])
        notional = round(random.uniform(50, 1000), 2)
        protection = random.choice([95, 70, 0])
        cur.execute(
            "INSERT INTO lending_commitments(borrower_grade, commitment_type, notional_millions, loss_protection_pct) VALUES (?,?,?,?);",
            (borrower_grade, ctype, notional, protection),
        )

    # warehouse_financing — inject 8 random rows
    for _ in range(8):
        asset = random.choice(["retail_loans", "corporate_loans", "RMBS", "CMBS"])
        outstanding = round(random.uniform(20, 500), 2)
        haircut = round(random.uniform(1, 15), 2)
        cur.execute(
            "INSERT INTO warehouse_financing(asset_type, outstanding_millions, haircut_pct) VALUES (?,?,?);",
            (asset, outstanding, haircut),
        )

    conn.commit()


################################################################################
# Entry point                                                                   #
################################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB for lease-payment question."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure deterministic generation for reproducibility
    random.seed(12345)

    _reset_db(args.output)
    conn = _connect(args.output)
    try:
        create_schema(conn)
        populate_lease_data(conn)
        populate_distractor_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
