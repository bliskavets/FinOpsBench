import argparse
import sqlite3
import os
import random


def create_augmented_database(db_path: str):
    """Create a more elaborate synthetic finance database.

    The schema purposefully introduces additional tables and rows to make the
    reasoning path longer and noisier while still containing the information
    required to compute working capital for 2008 (Current Assets – Current
    Liabilities = 164 – 62 = 102).
    """

    # Ensure a fresh file each run
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1) Core schema ---------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE financial_statements (
            statement_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year           INTEGER NOT NULL,
            statement_type TEXT NOT NULL       -- e.g. "Balance Sheet", "Income Statement"
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE balance_sheet_items (
            item_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id   INTEGER NOT NULL,
            item_name      TEXT NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY(statement_id) REFERENCES financial_statements(statement_id)
        );
        """
    )

    # 2) Ancillary knowledge tables (noise + potential helper info) ----------
    cur.execute(
        """
        CREATE TABLE glossary (
            term       TEXT PRIMARY KEY,
            definition TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE ratios (
            year       INTEGER,
            ratio_name TEXT,
            value      REAL,
            PRIMARY KEY(year, ratio_name)
        );
        """
    )

    # 3) Populate glossary with relevant finance terms ----------------------
    glossary_rows = [
        ("Working Capital", "Working capital equals Current Assets minus Current Liabilities."),
        ("Current Assets", "Assets expected to be converted into cash within one year."),
        ("Current Liabilities", "Obligations due within one year."),
        # a couple of red-herring definitions
        ("Debt-to-Equity", "Total Liabilities divided by Shareholders' Equity."),
        ("Quick Ratio", "(Current Assets – Inventories) / Current Liabilities."),
    ]
    cur.executemany("INSERT INTO glossary(term, definition) VALUES (?, ?);", glossary_rows)

    # 4) Insert financial statement containers for several years ------------
    years = [2006, 2007, 2008, 2009]
    for yr in years:
        cur.execute(
            "INSERT INTO financial_statements(year, statement_type) VALUES (?, ?);",
            (yr, "Balance Sheet"),
        )
    conn.commit()

    # Map: year -> statement_id
    cur.execute(
        "SELECT statement_id, year FROM financial_statements WHERE statement_type = 'Balance Sheet';"
    )
    id_for_year = {row[1]: row[0] for row in cur.fetchall()}

    # 5) True 2008 data (taken from the original scenario) -------------------
    bs_2008 = {
        "Current Assets": 164,
        "Noncurrent Assets": 103,
        "Total Assets": 267,
        "Current Liabilities": 62,
        "Noncurrent Liabilities": 199,
        "Total Liabilities": 261,
        "Net Assets Held For Sale": 6,
    }

    def add_item(year: int, name: str, amount: int):
        cur.execute(
            """
            INSERT INTO balance_sheet_items(statement_id, item_name, amount_millions)
            VALUES (?, ?, ?);
            """,
            (id_for_year[year], name, amount),
        )

    for name, amt in bs_2008.items():
        add_item(2008, name, amt)

    # 6) Synthetic noisy data for the other years ---------------------------
    random.seed(42)
    template_items = [
        "Current Assets",
        "Noncurrent Assets",
        "Total Assets",
        "Current Liabilities",
        "Noncurrent Liabilities",
        "Total Liabilities",
        "Inventories",
        "Goodwill",
        "Deferred Tax Assets",
        "Deferred Tax Liabilities",
    ]

    for yr in (2006, 2007, 2009):
        for it in template_items:
            if random.random() < 0.1:  # randomly omit some items for variability
                continue
            amount = random.randint(50, 500)
            add_item(yr, it, amount)

    # 7) Populate a few financial ratios to act as additional distractions ---
    ratio_rows = []
    for yr in years:
        ratio_rows.append((yr, "Debt-to-Equity", round(random.uniform(0.1, 2.5), 2)))
        ratio_rows.append((yr, "Current Ratio", round(random.uniform(0.4, 3.0), 2)))
    cur.executemany("INSERT INTO ratios(year, ratio_name, value) VALUES (?, ?, ?);", ratio_rows)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created."
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
