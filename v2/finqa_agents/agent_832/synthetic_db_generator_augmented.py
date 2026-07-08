import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------
# Helper functions
# ---------------------------

def execute_many(cur: sqlite3.Cursor, query: str, params_list: List[Tuple]):
    """Safely execute many insert statements."""
    cur.executemany(query, params_list)


# ---------------------------
# Core DB-building routine
# ---------------------------

def create_augmented_db(db_path: str):
    """Create a richer / more convoluted version of the synthetic finance DB.

    The augmented DB splits data across multiple tables (companies / metrics / yearly values)
    and sprinkles in extra, distracting data to lengthen the reasoning path.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Clean up from previous runs
    cur.execute("PRAGMA foreign_keys = OFF;")
    for tbl in [
        "yearly_company_metrics",
        "baseline_investment",
        "metrics",
        "companies",
    ]:
        cur.execute(f"DROP TABLE IF EXISTS {tbl}")

    # 1. Companies table
    cur.execute(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            sector TEXT
        )
        """
    )

    companies = [
        ("Edwards Lifesciences", "Healthcare Equipment"),
        ("S&P 500", "Index"),
        ("S&P 500 Healthcare Equipment Index", "Index"),
        # Irrelevant / decoy companies
        ("Acme Robotics", "Industrial"),
        ("Oceanic Holdings", "Financial"),
        ("Beta Pharmaceuticals", "Healthcare"),
    ]
    execute_many(cur, "INSERT INTO companies (name, sector) VALUES (?, ?)", companies)

    # Helper map name -> id
    cur.execute("SELECT id, name FROM companies")
    company_id_map = {name: cid for cid, name in cur.fetchall()}

    # 2. Metrics table
    cur.execute(
        """
        CREATE TABLE metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )
        """
    )

    metrics = [
        ("cumulative_value",),
        ("monthly_return",),  # Decoy metric
        ("dividend_yield",),  # Decoy metric
    ]
    execute_many(cur, "INSERT INTO metrics (name) VALUES (?)", metrics)

    # Helper map metric -> id
    cur.execute("SELECT id, name FROM metrics")
    metric_id_map = {name: mid for mid, name in cur.fetchall()}

    # 3. Baseline investment (single-row convenience table)
    cur.execute(
        """
        CREATE TABLE baseline_investment (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            amount REAL NOT NULL
        )
        """
    )
    cur.execute("INSERT INTO baseline_investment (id, amount) VALUES (1, 100.0)")

    # 4. Table with the yearly metric values
    cur.execute(
        """
        CREATE TABLE yearly_company_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id),
            FOREIGN KEY(metric_id) REFERENCES metrics(id),
            UNIQUE(company_id, year, metric_id)  -- prevent accidental duplicates
        )
        """
    )

    # ------------------------
    # Populate core data used to derive the target answer
    # ------------------------

    edwards_values = {
        2012: 127.54,
        2013: 93.01,
        2014: 180.17,
        2015: 223.42,
        2016: 265.06,
    }

    rows: List[Tuple] = []
    for yr, val in edwards_values.items():
        rows.append(
            (
                company_id_map["Edwards Lifesciences"],
                yr,
                metric_id_map["cumulative_value"],
                val,
            )
        )

    # ------------------------
    # Populate additional / distracting data
    # ------------------------

    # Add cumulative values for indexes (still potentially useful)
    sp500_vals = {2012: 116.00, 2013: 153.58, 2014: 174.60, 2015: 177.01, 2016: 198.18}
    sp500_hc_vals = {2012: 117.42, 2013: 150.28, 2014: 181.96, 2015: 194.37, 2016: 207.46}

    for yr, val in sp500_vals.items():
        rows.append((company_id_map["S&P 500"], yr, metric_id_map["cumulative_value"], val))
    for yr, val in sp500_hc_vals.items():
        rows.append(
            (
                company_id_map["S&P 500 Healthcare Equipment Index"],
                yr,
                metric_id_map["cumulative_value"],
                val,
            )
        )

    # Add random cumulative values for decoy companies (years 2012-2016)
    import random

    random.seed(42)  # deterministic noise
    decoy_years = range(2012, 2017)
    for decoy in ["Acme Robotics", "Oceanic Holdings", "Beta Pharmaceuticals"]:
        for yr in decoy_years:
            value = round(random.uniform(50, 300), 2)
            rows.append((company_id_map[decoy], yr, metric_id_map["cumulative_value"], value))

    # Insert all cumulative_value rows
    execute_many(
        cur,
        """
        INSERT INTO yearly_company_metrics (company_id, year, metric_id, value)
        VALUES (?, ?, ?, ?)
        """,
        rows,
    )

    # Insert decoy metrics (monthly_return, dividend_yield) for every company & year
    decoy_rows: List[Tuple] = []
    for comp_id in company_id_map.values():
        for yr in decoy_years:
            monthly_ret = round(random.uniform(-10, 15), 2)
            dividend = round(random.uniform(0, 5), 2)
            decoy_rows.append((comp_id, yr, metric_id_map["monthly_return"], monthly_ret))
            decoy_rows.append((comp_id, yr, metric_id_map["dividend_yield"], dividend))

    execute_many(
        cur,
        """
        INSERT INTO yearly_company_metrics (company_id, year, metric_id, value)
        VALUES (?, ?, ?, ?)
        """,
        decoy_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------
# CLI entry-point
# ---------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
