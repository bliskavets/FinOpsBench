import argparse
import random
import sqlite3
from datetime import datetime

"""
Augmented synthetic-database generator.
This version **drops** any pre-existing tables whose older schema might
conflict with the richer schema we now create.  Dropping the tables first
ensures idempotency: subsequent executions of this script will always end
up with the correct column layout (3 columns in *money_pool_balances*).
"""

# ---------------------------------------------------------------------------
# Ground-truth reference balances (amounts are expressed in *thousands*).
# ---------------------------------------------------------------------------
REFERENCE_BALANCES = {
    2011: 63191,   # receivable (positive)
    2010: 13672,   # receivable (positive)
    2009: 69317,   # receivable (positive)
    2008: -50794,  # payable    (negative)
}

# Distractor years used purely to add noise.
DISTRACTOR_YEARS = [y for y in range(2005, 2016) if y not in REFERENCE_BALANCES]

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def drop_existing_tables(conn: sqlite3.Connection) -> None:
    """Remove old tables so that we can safely recreate them with a new schema."""
    cur = conn.cursor()
    tables = [
        "money_pool_balances",
        "money_pool_transactions",
        "unit_conversions",
        "financial_statement_items",
    ]
    for tbl in tables:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")
    conn.commit()


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # 1️⃣  Year-end balances (core table).
    cur.execute(
        """
        CREATE TABLE money_pool_balances (
            year INTEGER PRIMARY KEY,
            amount_thousands INTEGER NOT NULL,
            balance_type TEXT CHECK(balance_type IN ('receivable','payable')) NOT NULL
        );
        """
    )

    # 2️⃣  Individual transactions – massive noise.
    cur.execute(
        """
        CREATE TABLE money_pool_transactions (
            txn_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            post_date TEXT NOT NULL,
            txn_type TEXT,
            amount_thousands INTEGER NOT NULL,
            description TEXT,
            FOREIGN KEY (year) REFERENCES money_pool_balances(year)
        );
        """
    )

    # 3️⃣  Unit-conversion lookup table.
    cur.execute(
        """
        CREATE TABLE unit_conversions (
            from_unit TEXT,
            to_unit TEXT,
            factor REAL,
            PRIMARY KEY (from_unit, to_unit)
        );
        """
    )

    # 4️⃣  Irrelevant financial-statement items (distractor).
    cur.execute(
        """
        CREATE TABLE financial_statement_items (
            item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER,
            statement TEXT,
            item_name TEXT,
            amount REAL
        );
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def populate_balances(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert reference years.
    for yr, amt in REFERENCE_BALANCES.items():
        cur.execute(
            "INSERT INTO money_pool_balances (year, amount_thousands, balance_type) VALUES (?,?,?);",
            (yr, amt, 'receivable' if amt >= 0 else 'payable'),
        )

    # Insert distractor years with random amounts that do NOT match the reference numbers.
    random.seed(42)
    for yr in DISTRACTOR_YEARS:
        amt = random.randint(-100_000, 100_000)
        # Ensure uniqueness vs reference values.
        while amt in REFERENCE_BALANCES.values():
            amt = random.randint(-100_000, 100_000)
        cur.execute(
            "INSERT INTO money_pool_balances (year, amount_thousands, balance_type) VALUES (?,?,?);",
            (yr, amt, 'receivable' if amt >= 0 else 'payable'),
        )

    conn.commit()


def populate_transactions(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    txn_types = ['interest', 'principal', 'inter-company transfer', 'fee', 'adjustment']
    random.seed(99)

    for yr in range(2005, 2016):
        for _ in range(random.randint(50, 120)):
            amount = random.randint(-5_000, 5_000)
            post_date = datetime(yr, random.randint(1, 12), random.randint(1, 28)).strftime('%Y-%m-%d')
            cur.execute(
                """
                INSERT INTO money_pool_transactions (year, post_date, txn_type, amount_thousands, description)
                VALUES (?,?,?,?,?);
                """,
                (yr, post_date, random.choice(txn_types), amount, f'Synthetic {random.choice(txn_types)}'),
            )
    conn.commit()


def populate_unit_conversions(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    conversions = [
        ('thousand', 'million', 0.001),
        ('million', 'thousand', 1000.0),
        ('thousand', 'billion', 1e-6),
        ('million', 'billion', 0.001),
        ('billion', 'million', 1000.0),
    ]
    cur.executemany("INSERT INTO unit_conversions VALUES (?,?,?);", conversions)
    conn.commit()


def populate_financial_statement_items(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    random.seed(123)
    for yr in range(2005, 2016):
        for statement in ['income', 'cash_flow', 'balance_sheet']:
            for _ in range(10):
                amount = random.uniform(-500_000, 500_000)
                cur.execute(
                    """
                    INSERT INTO financial_statement_items (year, statement, item_name, amount)
                    VALUES (?,?,?,?);
                    """,
                    (yr, statement, f'Item_{random.randint(1, 1000)}', amount),
                )
    conn.commit()

# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",  # keep the same filename expected by tools_augmented.py
        help="Path where the sqlite DB will be saved.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        drop_existing_tables(conn)
        create_schema(conn)
        populate_balances(conn)
        populate_transactions(conn)
        populate_unit_conversions(conn)
        populate_financial_statement_items(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
