import argparse
import sqlite3
import random
from datetime import datetime, timedelta

"""
Augmented Synthetic Finance Database Generator
----------------------------------------------
This version fixes the *schema-mismatch* issue that occurred when an older
(minimal) database already existed with a simpler `companies` table.

We defensively *drop* any pre-existing tables that collide with our new
schema **before** recreating them.  This guarantees that the columns we need
(`ticker`, `legal_name`, etc.) are present and avoids `sqlite3.OperationalError`.

The rest of the logic (inserting core data + plenty of distracting noise)
remains unchanged.
"""

###############################################################################
# 1.  DDL helpers                                                             #
###############################################################################

def drop_legacy_tables(cur: sqlite3.Cursor) -> None:
    """Remove any tables that may exist from a previous minimal schema."""
    tables = [
        "insider_transactions",
        "shareholder_stats",
        "dividends",
        "share_classes",
        "companies",
    ]
    for tbl in tables:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Ensure we start from a clean slate to avoid column-mismatch errors
    drop_legacy_tables(cur)

    # ----------------- CREATE TABLES (augmented schema) -------------------- #
    cur.execute(
        """
        CREATE TABLE companies (
            id              INTEGER PRIMARY KEY,
            ticker          TEXT UNIQUE NOT NULL,
            legal_name      TEXT NOT NULL,
            sector          TEXT,
            country         TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE share_classes (
            id                  INTEGER PRIMARY KEY,
            company_id          INTEGER NOT NULL,
            class_symbol        TEXT NOT NULL,          -- e.g. COM, PRF-A
            description         TEXT,
            total_outstanding   INTEGER,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE dividends (
            id                  INTEGER PRIMARY KEY,
            share_class_id      INTEGER NOT NULL,
            declaration_date    TEXT NOT NULL,      -- YYYY-MM-DD
            ex_date             TEXT,
            record_date         TEXT,
            payable_date        TEXT NOT NULL,
            dividend_per_share  REAL NOT NULL,      -- USD
            currency            TEXT DEFAULT 'USD',
            notes               TEXT,
            FOREIGN KEY (share_class_id) REFERENCES share_classes(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE shareholder_stats (
            id                  INTEGER PRIMARY KEY,
            share_class_id      INTEGER NOT NULL,
            snapshot_date       TEXT NOT NULL,
            registered_holders  INTEGER NOT NULL,
            source              TEXT,
            FOREIGN KEY (share_class_id) REFERENCES share_classes(id)
        );
        """
    )

    # Pure noise – never used in the correct plan
    cur.execute(
        """
        CREATE TABLE insider_transactions (
            id                  INTEGER PRIMARY KEY,
            company_id          INTEGER NOT NULL,
            insider_name        TEXT,
            transaction_date    TEXT,
            transaction_type    TEXT,
            shares              INTEGER,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )

    conn.commit()

###############################################################################
# 2.  DML helpers                                                             #
###############################################################################

def insert_company(cur: sqlite3.Cursor, ticker: str, name: str, sector: str = None, country: str = "USA") -> int:
    cur.execute(
        "INSERT INTO companies (ticker, legal_name, sector, country) VALUES (?, ?, ?, ?);",
        (ticker, name, sector, country),
    )
    return cur.lastrowid


def insert_share_class(cur: sqlite3.Cursor, company_id: int, symbol: str, desc: str, outstanding: int = None) -> int:
    cur.execute(
        "INSERT INTO share_classes (company_id, class_symbol, description, total_outstanding) VALUES (?, ?, ?, ?);",
        (company_id, symbol, desc, outstanding),
    )
    return cur.lastrowid


def populate_core_data(conn: sqlite3.Connection) -> None:
    """Populate the database with both *truthful* and *distracting* data."""

    cur = conn.cursor()

    # --------------------------- Primary company --------------------------- #
    exampleco_id = insert_company(cur, "EXCO", "ExampleCo Holdings Inc.", "Media")

    # Two share classes – common (relevant) and preferred (decoy)
    exampleco_com_id = insert_share_class(cur, exampleco_id, "COM", "Common Stock", 150_000_000)
    insert_share_class(cur, exampleco_id, "PRF-A", "Series-A Preferred", 5_000_000)  # decoy

    # Truthful dividend declaration for COM on 2019-02-13 @ $0.235/share
    cur.execute(
        """
        INSERT INTO dividends (share_class_id, declaration_date, ex_date, record_date, payable_date, dividend_per_share, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """,
        (
            exampleco_com_id,
            "2019-02-13",
            "2019-02-28",
            "2019-03-01",
            "2019-03-15",
            0.235,
            "Regular quarterly cash dividend",
        ),
    )

    # Correct snapshot for registered holders (10 000) exactly on declaration date
    cur.execute(
        """
        INSERT INTO shareholder_stats (share_class_id, snapshot_date, registered_holders, source)
        VALUES (?, ?, ?, ?);
        """,
        (exampleco_com_id, "2019-02-13", 10_000, "10-K filing"),
    )

    # Additional noisy snapshots
    noise_dates = ["2018-12-31", "2019-06-30", "2020-02-13"]
    noise_counts = [9_800, 10_200, 10_050]
    for d, c in zip(noise_dates, noise_counts):
        cur.execute(
            "INSERT INTO shareholder_stats (share_class_id, snapshot_date, registered_holders, source) VALUES (?, ?, ?, ?);",
            (exampleco_com_id, d, c, "internal report"),
        )

    # --------------------------- Decoy companies --------------------------- #
    sectors = ["Tech", "Finance", "Healthcare"]
    for i in range(5):
        cid = insert_company(cur, f"DEC{i}", f"DecoyCorp{i} Inc.", random.choice(sectors))
        cls_id = insert_share_class(cur, cid, "COM", "Common Stock")

        # Random dividend declarations 2017-2021
        for yr in range(2017, 2022):
            if random.random() < 0.5:
                base_date = datetime(yr, random.randint(1, 12), random.randint(1, 25))
                decl_date = base_date.strftime("%Y-%m-%d")
                pay_date = (base_date + timedelta(days=30)).strftime("%Y-%m-%d")
                amount = round(random.uniform(0.05, 1.25), 3)
                cur.execute(
                    "INSERT INTO dividends (share_class_id, declaration_date, payable_date, dividend_per_share) VALUES (?, ?, ?, ?);",
                    (cls_id, decl_date, pay_date, amount),
                )

            # Random shareholder snapshots
            for _ in range(2):
                snap_date = datetime(yr, random.randint(1, 12), random.randint(1, 28)).strftime("%Y-%m-%d")
                holders = random.randint(500, 5000)
                cur.execute(
                    "INSERT INTO shareholder_stats (share_class_id, snapshot_date, registered_holders) VALUES (?, ?, ?);",
                    (cls_id, snap_date, holders),
                )

    # ----------------------- Insider transactions (noise) ------------------ #
    insiders = ["John Doe", "Jane Smith", "Pat Johnson"]
    for _ in range(50):
        company_id = random.randint(1, 6)  # rough range incl. ExampleCo + decoys
        t_date = datetime(2019, random.randint(1, 12), random.randint(1, 28)).strftime("%Y-%m-%d")
        t_type = random.choice(["BUY", "SELL"])
        shares = random.randint(100, 10_000)
        cur.execute(
            "INSERT INTO insider_transactions (company_id, insider_name, transaction_date, transaction_type, shares) VALUES (?, ?, ?, ?, ?);",
            (company_id, random.choice(insiders), t_date, t_type, shares),
        )

    conn.commit()

###############################################################################
# 3.  Entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target SQLite database file (will be *overwritten*)",
    )
    args = parser.parse_args()

    # Open connection *and* ensure foreign-key constraints are enforced
    conn = sqlite3.connect(args.output)
    conn.execute("PRAGMA foreign_keys = ON;")

    try:
        create_schema(conn)
        populate_core_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
