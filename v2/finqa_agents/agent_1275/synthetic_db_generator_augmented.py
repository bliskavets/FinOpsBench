import argparse
import os
import sqlite3
from typing import List, Tuple

"""
Augmented Synthetic Database Generator
--------------------------------------
Creates a significantly richer SQLite database that models capital-structure
activity across multiple fiscal years.  The schema is intentionally split
into several tables to require JOINs (and therefore multi-hop reasoning via
higher-level tools) for retrieving the information needed to answer the
question.

Schema overview
===============
1. cost_components
   • component_id   INTEGER PRIMARY KEY
   • name           TEXT UNIQUE NOT NULL

2. debt_repurchase_costs  (one row per fiscal year – the *aggregate* figure)
   • fiscal_year    INTEGER PRIMARY KEY
   • total_cost_mn  REAL NOT NULL          -- total debt-repurchase cost in $mn

3. debt_repurchase_breakdown  (granular component rows)
   • id             INTEGER PRIMARY KEY
   • fiscal_year    INTEGER NOT NULL       -- FK → debt_repurchase_costs
   • component_id   INTEGER NOT NULL       -- FK → cost_components
   • amount_mn      REAL NOT NULL          -- $mn amount for this component

4. share_repurchase_activity  (noise table, not needed for the task)
   • id             INTEGER PRIMARY KEY
   • fiscal_year    INTEGER NOT NULL
   • shares_mn      REAL NOT NULL
   • cash_spent_mn  REAL NOT NULL

5. debt_maturities  (additional noise / complexity)
   • id             INTEGER PRIMARY KEY
   • fiscal_year    INTEGER NOT NULL
   • maturity_type  TEXT NOT NULL
   • amount_mn      REAL NOT NULL

The answer to the task is still fully derivable from a combination of
`debt_repurchase_costs`, `cost_components`, and `debt_repurchase_breakdown`.
The other tables are there purely to increase search space.
"""

################################################################################
# Helper functions
################################################################################

def create_connection(path: str) -> sqlite3.Connection:
    """(Re)creates an empty SQLite DB file and returns open connection."""
    if os.path.exists(path):
        os.remove(path)
    return sqlite3.connect(path)


################################################################################
# Schema creation
################################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE cost_components (
            component_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE debt_repurchase_costs (
            fiscal_year INTEGER PRIMARY KEY,
            total_cost_mn REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE debt_repurchase_breakdown (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            component_id INTEGER NOT NULL,
            amount_mn REAL NOT NULL,
            FOREIGN KEY (fiscal_year)  REFERENCES debt_repurchase_costs(fiscal_year),
            FOREIGN KEY (component_id) REFERENCES cost_components(component_id)
        );
        """
    )

    # Noise / distraction tables ------------------------------------------------
    cur.execute(
        """
        CREATE TABLE share_repurchase_activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            shares_mn REAL NOT NULL,
            cash_spent_mn REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE debt_maturities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            maturity_type TEXT NOT NULL,
            amount_mn REAL NOT NULL
        );
        """
    )

    conn.commit()

################################################################################
# Data population helpers
################################################################################

def insert_cost_components(cur: sqlite3.Cursor, names: List[str]):
    cur.executemany("INSERT INTO cost_components (name) VALUES (?);", [(n,) for n in names])


def fetch_component_id(cur: sqlite3.Cursor, name: str) -> int:
    row = cur.execute("SELECT component_id FROM cost_components WHERE name = ?;", (name,)).fetchone()
    if row is None:
        raise ValueError(f"Component '{name}' not found (BUG in generator).")
    return row[0]


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Populate cost components (includes both needed & irrelevant ones)
    component_names = [
        "noncash interest rate swap losses",
        "purchase premium",
        "noncash unamortized cost of issuance expense",
        # Irrelevant / extra components for other fiscal years
        "bond extinguishment fee",
        "early redemption call premium",
        "hedging ineffectiveness charge",
    ]
    insert_cost_components(cur, component_names)

    # Insert debt repurchase aggregate costs -------------------------------
    aggregates: List[Tuple[int, float]] = [
        (2005, 137.0),  # THE year we care about
        (2006, 0.0),    # intentionally zero to mislead naive agents
        (2004, 215.0),  # random historical data (noise)
    ]
    cur.executemany("INSERT INTO debt_repurchase_costs (fiscal_year, total_cost_mn) VALUES (?, ?);", aggregates)

    # Insert breakdown rows -------------------------------------------------
    # Helper lambda for brevity
    add = lambda fy, comp, amt: cur.execute(
        "INSERT INTO debt_repurchase_breakdown (fiscal_year, component_id, amount_mn) VALUES (?, ?, ?);",
        (fy, fetch_component_id(cur, comp), amt),
    )

    # True 2005 data from scenario
    add(2005, "noncash interest rate swap losses", 73.0)
    add(2005, "purchase premium", 59.0)
    add(2005, "noncash unamortized cost of issuance expense", 5.0)

    # Noise rows for other years / components
    add(2004, "bond extinguishment fee", 100.0)
    add(2004, "early redemption call premium", 115.0)
    add(2006, "hedging ineffectiveness charge", 12.0)

    # Populate share_repurchase_activity (completely irrelevant)
    share_rows = [
        (2005, 17.0, 771.0),
        (2006, 19.0, 892.0),
        (2004, 12.5, 600.0),
    ]
    cur.executemany(
        "INSERT INTO share_repurchase_activity (fiscal_year, shares_mn, cash_spent_mn) VALUES (?, ?, ?);",
        share_rows,
    )

    # Populate debt_maturities (irrelevant)
    debt_mat_rows = [
        (2005, "Long-term notes", 2100.0),
        (2006, "Commercial paper", 1500.0),
        (2004, "Bank revolver", 925.0),
    ]
    cur.executemany(
        "INSERT INTO debt_maturities (fiscal_year, maturity_type, amount_mn) VALUES (?, ?, ?);",
        debt_mat_rows,
    )

    conn.commit()

################################################################################
# Main entry point
################################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="SQLite DB path to create (default: synthetic_finance.db)"
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()