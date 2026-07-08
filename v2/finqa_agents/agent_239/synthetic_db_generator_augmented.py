import argparse
import sqlite3
import os
import random
from datetime import datetime

def create_tables(conn):
    cur = conn.cursor()

    # Table 1 : High-level cash-flow categories
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cashflow_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            category TEXT NOT NULL,          -- e.g. 'operations', 'investing', 'financing'
            amount_millions REAL NOT NULL
        );
        """
    )

    # Table 2 : Detailed reconciliation items that tie net income to CFO
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reconciliation_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            item_name TEXT NOT NULL,        -- e.g. 'non cash items', 'working capital change'
            amount_millions REAL NOT NULL
        );
        """
    )

    # Table 3 : A mapping layer that tells which table / key to use for a logical metric name
    #  (This allows multi-hop retrieval for the agent.)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_map (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            logical_metric TEXT NOT NULL,   -- e.g. 'cash from operations', 'non cash items'
            target_table TEXT NOT NULL,     -- either 'cashflow_summary' or 'reconciliation_items'
            target_key TEXT NOT NULL        -- value to search for in category/item_name column
        );
        """
    )

    # Distraction table 4 : capital expenditure data (not needed for the answer)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS capital_expenditures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            description TEXT
        );
        """
    )

    conn.commit()


def populate_core_financials(conn):
    """Insert just enough real data + plenty of noise for the agent."""
    cur = conn.cursor()

    # --- Essential rows ---------------------------------------------
    cashflow_rows = [
        (2018, "operations", 2357),
        (2017, "operations", 2227),
        (2016, "operations", 1619),
    ]
    cur.executemany(
        "INSERT INTO cashflow_summary (year, category, amount_millions) VALUES (?,?,?);",
        cashflow_rows,
    )

    recon_rows = [
        (2018, "non cash items", 287),
        (2017, "non cash items", 1397),
        (2016, "non cash items", 514),
    ]
    cur.executemany(
        "INSERT INTO reconciliation_items (year, item_name, amount_millions) VALUES (?,?,?);",
        recon_rows,
    )

    # --- Metric map so an agent can discover where to query ----------
    map_rows = [
        ("cash from operations", "cashflow_summary", "operations"),
        ("non cash items", "reconciliation_items", "non cash items"),
    ]
    cur.executemany(
        "INSERT INTO metric_map (logical_metric, target_table, target_key) VALUES (?,?,?);",
        map_rows,
    )

    # --- Extra misleading / irrelevant data -------------------------
    # Add other categories and years to cashflow_summary
    extra_cashflow_categories = ["investing", "financing"]
    for yr in (2016, 2017, 2018, 2019, 2020):
        for cat in extra_cashflow_categories:
            amt = random.uniform(-4000, 4000)
            cur.execute(
                "INSERT INTO cashflow_summary (year, category, amount_millions) VALUES (?,?,?);",
                (yr, cat, round(amt, 2)),
            )

    # Add many reconciliation noise items
    noise_items = [
        "working capital change",
        "depreciation",
        "share based comp",
        "deferred taxes",
        "other non cash charges",
    ]
    for yr in (2016, 2017, 2018, 2019, 2020):
        for item in noise_items:
            if item == "depreciation" and yr == 2018:
                # to confuse agent — large number compared to the real item
                amt = 2000
            else:
                amt = random.uniform(-1500, 1500)
            cur.execute(
                "INSERT INTO reconciliation_items (year, item_name, amount_millions) VALUES (?,?,?);",
                (yr, item, round(amt, 2)),
            )

    # Capital expenditures – distraction dataset
    for yr in range(2015, 2021):
        amt = random.uniform(100, 800)
        cur.execute(
            "INSERT INTO capital_expenditures (year, amount_millions, description) VALUES (?,?,?);",
            (yr, round(amt, 2), "routine capex"),
        )

    conn.commit()


def generate_augmented_db(path: str):
    if os.path.exists(path):
        os.remove(path)  # ensure clean rebuild
    conn = sqlite3.connect(path)
    try:
        create_tables(conn)
        populate_core_financials(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path at which to write the SQLite DB.",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)
    print(f"Augmented synthetic database created at {args.output} ({datetime.now()})")