import argparse
import sqlite3
import random
from pathlib import Path

"""
Synthetic Database Generator – Augmented Version
------------------------------------------------
A richer SQLite database with additional noise intended to make the reasoning
path longer.  The numbers required to answer the evaluation question are still
present, but they are hidden among many other rows.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1. Companies
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # 2. Line-items
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS line_items (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # 3. Generic fact table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_data (
            company_id   INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            line_item_id INTEGER NOT NULL,
            amount       REAL    NOT NULL,
            PRIMARY KEY (company_id, year, line_item_id),
            FOREIGN KEY (company_id)   REFERENCES companies(id),
            FOREIGN KEY (line_item_id) REFERENCES line_items(id)
        );
        """
    )

    # 4. Legacy table retained so that simple tools continue to work
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS redeemable_non_controlling_interest (
            year INTEGER PRIMARY KEY,
            balance_at_december31 REAL NOT NULL
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection) -> None:
    """Populate the DB with both relevant and distracting rows."""
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1️⃣  Companies
    # ------------------------------------------------------------------
    company_names = [
        "CME Group",         # id = 1 (target)
        "Alpha Corp",
        "Beta Holdings",
        "Delta Ventures",
    ]
    cur.executemany("INSERT OR IGNORE INTO companies (name) VALUES (?);", [(n,) for n in company_names])

    cur.execute("SELECT id, name FROM companies;")
    company_id_by_name = {name: cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # 2️⃣  Line items
    # ------------------------------------------------------------------
    line_item_names = [
        "Total Assets",
        "Total Liabilities",
        "Revenue",
        "Net Income",
        "Redeemable Non-Controlling Interest Balance December 31",  # important
    ]
    cur.executemany("INSERT OR IGNORE INTO line_items (name) VALUES (?);", [(n,) for n in line_item_names])

    cur.execute("SELECT id, name FROM line_items;")
    line_item_id_by_name = {name: lid for lid, name in cur.fetchall()}

    # Helper for noise amounts
    def rand_amt(low: float = 50.0, high: float = 1000.0) -> float:
        return round(random.uniform(low, high), 1)

    # ------------------------------------------------------------------
    # 3️⃣  Financial data – critical + lots of noise
    # ------------------------------------------------------------------
    rows = []
    target_item = "Redeemable Non-Controlling Interest Balance December 31"
    cme_id = company_id_by_name["CME Group"]
    target_line_id = line_item_id_by_name[target_item]

    critical_values = {2010: 68.1, 2011: 70.3, 2012: 80.8}
    for yr, amt in critical_values.items():
        rows.append((cme_id, yr, target_line_id, amt))

    years = [2009, 2010, 2011, 2012, 2013]
    for comp in company_names:
        cid = company_id_by_name[comp]
        for yr in years:
            for li in line_item_names:
                lid = line_item_id_by_name[li]
                # skip the already-inserted critical rows
                if comp == "CME Group" and li == target_item and yr in critical_values:
                    continue
                rows.append((cid, yr, lid, rand_amt()))

    cur.executemany(
        """
        INSERT OR REPLACE INTO financial_data (company_id, year, line_item_id, amount)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )

    # ------------------------------------------------------------------
    # 4️⃣  Legacy table population
    # ------------------------------------------------------------------
    legacy_rows = [(yr, amt) for yr, amt in critical_values.items()]
    cur.executemany(
        """
        INSERT OR REPLACE INTO redeemable_non_controlling_interest (year, balance_at_december31)
        VALUES (?, ?);
        """,
        legacy_rows,
    )

    conn.commit()


def build_database(db_path: str) -> None:
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path to the SQLite DB file to create")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
