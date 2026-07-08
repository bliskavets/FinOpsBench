import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a MORE COMPLEX synthetic SQLite database that still contains enough
information to compute the percentage change in consolidated net cash flows
used for investing activities from 2009 to 2010.  The data are no longer
stored as a single aggregated number; instead, multiple cash-flow components
must be combined and converted from **millions** to **billions** of USD.

Schema (augmented)
==================
1. Table: investing_cash_flow_components
   • year              INTEGER   – Fiscal year (e.g., 2010)
   • component_name     TEXT      – E.g. "purchase_fixed_maturities"
   • direction          TEXT      – Either "inflow" or "outflow"
   • amount_millions    REAL      – Absolute magnitude in *millions* USD
   PRIMARY KEY (year, component_name)

2. Table: financing_cash_flow_components  (IRRELEVANT FOR THE ANSWER)
   – Same columns as the table above; populated with decoy rows to add noise.

The agent (or the reference plan) must:
   • Retrieve **all** investing components for a given year.
   • Convert each amount from millions → billions.
   • Apply sign based on the `direction` column (outflow = −, inflow = +).
   • Sum the signed values to obtain the net investing cash-flow (in billions).

Only after these steps can the percentage change be computed.  Extra,
irrelevant rows/years are inserted to increase the search space.
"""

INVESTING_COMPONENTS = {
    # year : list[(component_name, direction, amount_millions)]
    2010: [
        ("purchase_fixed_maturities", "outflow", 5000),  # –5,000   ➜ −5.0 B
        ("sale_fixed_maturities",     "inflow",  800),  # + 800    ➜ +0.8 B
        ("acquisition_rain_hail",     "outflow",  0),   # noise, keeps story consistent
    ],  # Net = −4.2 B (matches scenario: $4.2 billion used)
    2009: [
        ("purchase_fixed_maturities", "outflow", 4200),  # −4.2  B
        ("sale_fixed_maturities",     "inflow",  1000), # +1.0  B
    ],  # Net = −3.2 B
    # Extra, irrelevant years (decoys)
    2011: [
        ("purchase_fixed_maturities", "outflow", 5100),
        ("sale_fixed_maturities",     "inflow",  900),
    ],
    2008: [
        ("purchase_fixed_maturities", "outflow", 3800),
        ("sale_fixed_maturities",     "inflow",  600),
    ],
}

FINANCING_COMPONENTS = {
    2010: [
        ("issuance_long_term_debt",  "inflow",  699),
        ("reverse_repurchase_agreements", "inflow", 1000),
        ("debt_repayment",            "outflow", 659),
        ("share_repurchases",         "outflow", 235),
    ],
    2009: [
        ("issuance_long_term_debt",  "inflow",  500),
        ("net_repayment_debt_rra",   "outflow", 466),
    ],
    2011: [  # extra noise
        ("issuance_long_term_debt",  "inflow",  350),
    ],
}


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS investing_cash_flow_components (
            year            INTEGER NOT NULL,
            component_name  TEXT    NOT NULL,
            direction       TEXT    CHECK(direction IN ('inflow','outflow')) NOT NULL,
            amount_millions REAL    NOT NULL,
            PRIMARY KEY (year, component_name)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financing_cash_flow_components (
            year            INTEGER NOT NULL,
            component_name  TEXT    NOT NULL,
            direction       TEXT    CHECK(direction IN ('inflow','outflow')) NOT NULL,
            amount_millions REAL    NOT NULL,
            PRIMARY KEY (year, component_name)
        );
        """
    )

    conn.commit()


def seed_table(conn: sqlite3.Connection, table_name: str, data_dict):
    cur = conn.cursor()
    rows = []
    for year, components in data_dict.items():
        for component_name, direction, amount_millions in components:
            rows.append((year, component_name, direction, amount_millions))

    cur.executemany(
        f"""
        INSERT OR REPLACE INTO {table_name}
            (year, component_name, direction, amount_millions)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))

    try:
        create_schema(conn)
        seed_table(conn, "investing_cash_flow_components", INVESTING_COMPONENTS)
        seed_table(conn, "financing_cash_flow_components", FINANCING_COMPONENTS)
    finally:
        conn.close()

    print(f"Augmented synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()