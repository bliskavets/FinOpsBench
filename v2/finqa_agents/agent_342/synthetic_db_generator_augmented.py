import argparse
import sqlite3
import os
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helper data ----------------------------------------------------------------
# ---------------------------------------------------------------------------

OPERATING_PAYMENTS: List[Tuple[str, int]] = [
    ("2007", 5320),
    ("2008", 5335),
    ("2009", 5075),
    ("2010", 4659),
    ("2011", 4712),
    ("2012 and thereafter", 12798),  # keep the textual label for realism
]

# Irrelevant (distractor) categories so that the DB is more complex
FINANCE_PAYMENTS: List[Tuple[str, int]] = [
    ("2007", 6400),
    ("2008", 6500),
    ("2009", 6200),
    ("2010", 6000),
    ("2011", 5900),
    ("2012 and thereafter", 15000),
]

MAINTENANCE_PAYMENTS: List[Tuple[str, int]] = [
    ("2008", 200),
    ("2009", 250),
    ("2010", 260),
    ("2011", 270),
]

# Map category name -> data rows
CATEGORY_PAYMENTS = {
    "Operating": OPERATING_PAYMENTS,
    "Finance": FINANCE_PAYMENTS,
    "Maintenance": MAINTENANCE_PAYMENTS,
}

# ---------------------------------------------------------------------------
# Database creation ----------------------------------------------------------
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    """Create a richer SQLite database modelling lease payments.

    The schema is deliberately split into multiple tables so that answering
    even a simple question requires several joins (or multiple tool calls).
    """

    # Start fresh on every run so that subsequent executions are deterministic
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Core tables
    # ------------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE lease_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    # Each row represents a payment scheduled for a specific category / year
    cur.execute(
        """
        CREATE TABLE lease_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            year_label TEXT NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES lease_categories(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert data
    # ------------------------------------------------------------------

    category_id_map = {}
    for category_name in CATEGORY_PAYMENTS:
        cur.execute("INSERT INTO lease_categories (name) VALUES (?);", (category_name,))
        category_id = cur.lastrowid
        category_id_map[category_name] = category_id

    # Populate lease_payments
    for category_name, rows in CATEGORY_PAYMENTS.items():
        cat_id = category_id_map[category_name]
        cur.executemany(
            "INSERT INTO lease_payments (category_id, year_label, amount_thousands) VALUES (?, ?, ?);",
            [(cat_id, year_lbl, amt) for year_lbl, amt in rows],
        )

    # ------------------------------------------------------------------
    # Irrelevant / noise tables (to mislead overly curious agents)
    # ------------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE lease_locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location_name TEXT NOT NULL UNIQUE
        );
        """
    )
    cur.executemany(
        "INSERT INTO lease_locations (location_name) VALUES (?);",
        [
            ("Connecticut Office",),
            ("San Diego Distribution",),
            ("Tokyo Lab",),
            ("Singapore Hub",),
            ("Shanghai Warehouse",),
            ("Amsterdam Sales",),
        ],
    )

    # A mapping table between payments and locations (contents unused for the
    # actual answer but increases graph complexity)
    cur.execute(
        """
        CREATE TABLE lease_payment_locations (
            payment_id INTEGER NOT NULL,
            location_id INTEGER NOT NULL,
            FOREIGN KEY (payment_id) REFERENCES lease_payments(id),
            FOREIGN KEY (location_id) REFERENCES lease_locations(id),
            PRIMARY KEY (payment_id, location_id)
        );
        """
    )

    # Arbitrarily link each payment to a random location (same one for all
    # payments here to keep implementation simple – analytical agents still
    # need to ignore the table).
    cur.execute("SELECT id FROM lease_payments;")
    all_payment_ids = [row[0] for row in cur.fetchall()]
    cur.execute("SELECT id FROM lease_locations LIMIT 1;")
    default_loc_id = cur.fetchone()[0]
    cur.executemany(
        "INSERT INTO lease_payment_locations (payment_id, location_id) VALUES (?, ?);",
        [(pid, default_loc_id) for pid in all_payment_ids],
    )

    # Finalise
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB for the lease payments scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
