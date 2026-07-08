import argparse
import sqlite3
import os
import random
from datetime import datetime, timedelta

"""
This is the *augmented* version of the synthetic-database generator.  
Compared with the lightweight version, the schema here is intentionally
more elaborate.  The same pieces of data that are **actually** necessary
for the final answer are now hidden behind indirections, while a large
amount of completely irrelevant but realistic-looking finance data is
added in order to raise the difficulty for a tool-calling agent.

Schema overview (only the parts ultimately needed for the answer are
marked with ➜):

1. yearly_commitments                – 2016-2020 enforceable amounts
2. long_term_commitments      ➜      – buckets beyond 2020 (thereafter)
3. period_mapping              ➜      – maps human labels (e.g. “thereafter”) to the internal code used in
                                         long_term_commitments
4. commitments_totals          ➜      – grand totals for various categories (only one of them is needed)
5. vendor_master                      – random supplier reference data
6. vendor_commitments                – noisy commitments per vendor (irrelevant)
7. environmental_reserves            – disclosure for environmental matters (irrelevant)
8. fx_rates                          – random historic foreign-exchange data (irrelevant)
"""

# ---------------------------------------------------------------------------
# Helper functions to create each table
# ---------------------------------------------------------------------------

def create_yearly_commitments(conn):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS yearly_commitments")
    cur.execute(
        """
        CREATE TABLE yearly_commitments (
            fiscal_year INTEGER PRIMARY KEY,
            amount_millions REAL
        );
        """
    )

    data = [
        (2016, 95.3),
        (2017, 60.3),
        (2018, 28.0),
        (2019, 28.0),
        (2020, 23.4),
    ]
    cur.executemany(
        "INSERT INTO yearly_commitments (fiscal_year, amount_millions) VALUES (?, ?);",
        data,
    )
    conn.commit()


def create_long_term_commitments(conn):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS long_term_commitments")
    cur.execute(
        """
        CREATE TABLE long_term_commitments (
            period_code TEXT PRIMARY KEY,
            description TEXT,
            amount_millions REAL
        );
        """
    )

    # Only LT1 (thereafter) is relevant; LT2/LT3 are decoys
    data = [
        ("LT1", "Commitments after 2020 (thereafter)", 77.0),  # Relevant bucket
        ("LT2", "Commitments after 2030 (illustrative)", 12.5),
        ("LT3", "Indefinite renewals", 4.2),
    ]
    cur.executemany(
        "INSERT INTO long_term_commitments (period_code, description, amount_millions) VALUES (?, ?, ?);",
        data,
    )
    conn.commit()


def create_period_mapping(conn):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS period_mapping")
    cur.execute(
        """
        CREATE TABLE period_mapping (
            period_code TEXT PRIMARY KEY,
            human_label TEXT UNIQUE
        );
        """
    )

    data = [
        ("LT1", "thereafter"),
        ("LT2", "beyond_2030"),
        ("LT3", "open_ended"),
    ]
    cur.executemany(
        "INSERT INTO period_mapping (period_code, human_label) VALUES (?, ?);",
        data,
    )
    conn.commit()


def create_commitments_totals(conn):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS commitments_totals")
    cur.execute(
        """
        CREATE TABLE commitments_totals (
            category TEXT PRIMARY KEY,
            total_millions REAL
        );
        """
    )

    rows = [
        ("enforceable_total", 312.0),  # The only row actually needed
        ("2015_executed", 299.6),
        ("2014_executed", 265.9),
        ("legacy_contracts", 61.7),
    ]
    cur.executemany(
        "INSERT INTO commitments_totals (category, total_millions) VALUES (?, ?);",
        rows,
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Noise / decoy tables to increase complexity
# ---------------------------------------------------------------------------

def create_vendor_master(conn):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS vendor_master")
    cur.execute(
        """
        CREATE TABLE vendor_master (
            vendor_id INTEGER PRIMARY KEY,
            vendor_name TEXT,
            industry TEXT
        );
        """
    )
    vendors = [
        (1, "Global Fiber Inc.", "Raw Materials"),
        (2, "EnergyCo", "Utilities"),
        (3, "PackLogix", "Logistics"),
        (4, "ChemWorks", "Chemicals"),
    ]
    cur.executemany(
        "INSERT INTO vendor_master VALUES (?, ?, ?);",
        vendors,
    )
    conn.commit()


def create_vendor_commitments(conn):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS vendor_commitments")
    cur.execute(
        """
        CREATE TABLE vendor_commitments (
            vendor_id INTEGER,
            commitment_date TEXT,
            amount_millions REAL,
            FOREIGN KEY(vendor_id) REFERENCES vendor_master(vendor_id)
        );
        """
    )

    rows = []
    for _ in range(200):
        vendor_id = random.randint(1, 4)
        date = (datetime(2013, 1, 1) + timedelta(days=random.randint(0, 365 * 3))).isoformat()
        amt = round(random.uniform(0.1, 10.0), 2)
        rows.append((vendor_id, date, amt))
    cur.executemany(
        "INSERT INTO vendor_commitments (vendor_id, commitment_date, amount_millions) VALUES (?, ?, ?);",
        rows,
    )
    conn.commit()


def create_environmental_reserves(conn):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS environmental_reserves")
    cur.execute(
        """
        CREATE TABLE environmental_reserves (
            reserve_id INTEGER PRIMARY KEY,
            reserve_type TEXT,
            amount_millions REAL
        );
        """
    )
    cur.executemany(
        "INSERT INTO environmental_reserves (reserve_type, amount_millions) VALUES (?, ?);",
        [
            ("remediation", 8.5),
            ("asset_retirement", 15.8),
        ],
    )
    conn.commit()


def create_fx_rates(conn):
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS fx_rates")
    cur.execute(
        """
        CREATE TABLE fx_rates (
            rate_date TEXT,
            currency TEXT,
            rate REAL
        );
        """
    )

    # Generate some dummy USD/EUR and USD/CAD data
    start = datetime(2015, 1, 1)
    rows = []
    for i in range(180):  # half-year of data
        d = start + timedelta(days=i)
        rows.append((d.isoformat(), "EUR", round(random.uniform(1.05, 1.20), 4)))
        rows.append((d.isoformat(), "CAD", round(random.uniform(0.72, 0.82), 4)))
    cur.executemany("INSERT INTO fx_rates VALUES (?, ?, ?);", rows)
    conn.commit()

# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate *augmented* synthetic finance SQLite DB (hard version)."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # (Re-)Create database
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)

    # Build schema & populate
    create_yearly_commitments(conn)
    create_long_term_commitments(conn)
    create_period_mapping(conn)
    create_commitments_totals(conn)

    # Noise
    create_vendor_master(conn)
    create_vendor_commitments(conn)
    create_environmental_reserves(conn)
    create_fx_rates(conn)

    conn.close()
    print(f"Augmented synthetic finance DB created at {args.output}")


if __name__ == "__main__":
    main()
