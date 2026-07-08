import argparse
import sqlite3
from pathlib import Path

"""
Augmented Synthetic DB Generator
--------------------------------
This script creates a more elaborate SQLite database representing
financial information for several energy companies across multiple
years and quarters.  The data are purposely richer than what is strictly
necessary so that an autonomous agent will have to navigate a larger
schema and avoid irrelevant information.

Schema
======
companies(
    company_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT UNIQUE NOT NULL
)

quarterly_net_revenue(
    company_id  INTEGER NOT NULL,
    year        INTEGER NOT NULL,
    quarter     INTEGER NOT NULL,         -- 1–4
    net_revenue_millions REAL NOT NULL,
    PRIMARY KEY (company_id, year, quarter),
    FOREIGN KEY(company_id) REFERENCES companies(company_id)
)

revenue_variances(
    variance_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id  INTEGER NOT NULL,
    year        INTEGER NOT NULL,         -- year the variance pertains to
    category    TEXT    NOT NULL,         -- e.g. "volume/weather"
    amount_millions REAL NOT NULL,
    FOREIGN KEY(company_id) REFERENCES companies(company_id)
)

Only the quarterly_net_revenue rows for Entergy Texas, Inc. (2007 & 2008)
are strictly needed to answer the original question; everything else is
additional complexity.
"""

# ----------------------------------------------------------------------------
# Helper functions
# ----------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quarterly_net_revenue (
            company_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            net_revenue_millions REAL NOT NULL,
            PRIMARY KEY (company_id, year, quarter),
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS revenue_variances (
            variance_id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );
        """
    )

    conn.commit()


def insert_company(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("INSERT OR IGNORE INTO companies(name) VALUES (?);", (name,))
    conn.commit()
    cur.execute("SELECT company_id FROM companies WHERE name = ?;", (name,))
    return cur.fetchone()[0]


def populate_enterprise_texas(conn: sqlite3.Connection, company_id: int):
    """Populate Entergy Texas, Inc. specific data (both necessary & extra)."""
    cur = conn.cursor()
    # Quarterly net revenue for 2007 (sum = 442.3)
    data_2007 = [
        (company_id, 2007, 1, 110.2),
        (company_id, 2007, 2, 111.0),
        (company_id, 2007, 3, 112.5),
        (company_id, 2007, 4, 108.6),
    ]
    # Quarterly net revenue for 2008 (sum = 440.9)
    data_2008 = [
        (company_id, 2008, 1, 108.0),
        (company_id, 2008, 2, 111.5),
        (company_id, 2008, 3, 110.0),
        (company_id, 2008, 4, 111.4),
    ]
    cur.executemany(
        """
        INSERT OR REPLACE INTO quarterly_net_revenue(company_id, year, quarter, net_revenue_millions)
        VALUES (?, ?, ?, ?);
        """,
        data_2007 + data_2008,
    )

    # Variance breakdown for 2008 vs 2007 (not required for the final answer but good decoys)
    variances = [
        (company_id, 2008, "volume/weather", -4.6),
        (company_id, 2008, "reserve equalization", -3.3),
        (company_id, 2008, "securitization transition charge", 9.1),
        (company_id, 2008, "fuel recovery", 7.5),
        (company_id, 2008, "other", -10.1),
    ]
    cur.executemany(
        """
        INSERT INTO revenue_variances(company_id, year, category, amount_millions)
        VALUES (?, ?, ?, ?);
        """,
        variances,
    )
    conn.commit()


def populate_decoy_companies(conn: sqlite3.Connection):
    """Insert additional companies and noisy data to make the environment harder."""
    cur = conn.cursor()
    # Some dummy companies with varying revenue patterns
    decoy_specs = {
        "Enron LLC": {
            2006: [190.0, 195.5, 200.1, 198.9],
            2007: [200.0, 210.0, 190.0, 205.0],
            2008: [195.0, 205.0, 210.0, 215.0],
        },
        "Duke Energy": {
            2007: [500.0, 510.0, 515.0, 520.0],
            2008: [530.0, 525.0, 535.0, 540.0],
            2009: [545.0, 550.0, 555.0, 560.0],
        },
        "Southern Power": {
            2008: [300.0, 305.0, 310.0, 315.0],
            2009: [320.0, 325.0, 330.0, 335.0],
        },
    }

    for company_name, years_dict in decoy_specs.items():
        cid = insert_company(conn, company_name)
        rows = []
        for yr, quarters in years_dict.items():
            for qtr, value in enumerate(quarters, start=1):
                rows.append((cid, yr, qtr, value))
        cur.executemany(
            """
            INSERT OR REPLACE INTO quarterly_net_revenue(company_id, year, quarter, net_revenue_millions)
            VALUES (?, ?, ?, ?);
            """,
            rows,
        )
    conn.commit()


# ----------------------------------------------------------------------------
# Main entry point
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)

        # Insert companies and their data
        etx_id = insert_company(conn, "Entergy Texas, Inc.")
        populate_enterprise_texas(conn, etx_id)

        populate_decoy_companies(conn)

        print(f"Augmented synthetic DB created at: {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()