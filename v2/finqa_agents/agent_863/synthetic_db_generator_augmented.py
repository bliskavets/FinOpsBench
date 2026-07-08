import argparse
import sqlite3
from typing import List, Tuple

# -----------------------------------------------------------------------------
#  Augmented Synthetic Database Generator for the "Future Minimum Rental
#  Payments" scenario.  The goal is to generate a richer schema with decoy
#  information so that retrieval of the relevant data requires more reasoning
#  steps (JOINs + category filtering), while still keeping the ground-truth
#  values embedded in the tables.
# -----------------------------------------------------------------------------

# Ground-truth operating-lease amounts (in millions)
OPERATING_PAYMENTS = {
    "2008": 317.0,
    "2009": 275.0,
    "2010": 236.0,
    "2011": 214.0,
    "2012": 191.0,
    "later years": 597.0,
    "total minimum payments required": 1830.0,
}

# Additional decoy categories and dummy values to populate the DB so that an
# agent must explicitly filter on the correct lease category.
DECOY_CATEGORIES = {
    "Finance": {
        "2008": 120.5,
        "2009": 118.3,
        "2010": 130.0,
        "2011": 125.0,
        "2012": 110.0,
        "later years": 450.0,
        "total minimum payments required": 1053.8,
    },
    "Maintenance": {
        "2008": 45.0,
        "2009": 44.0,
        "2010": 40.0,
        "2011": 38.0,
        "2012": 35.0,
        "later years": 120.0,
        "total minimum payments required": 322.0,
    },
    # Sublease income is modelled as negative numbers (income reducing expense)
    "SubleaseIncome": {
        "2008": -12.0,
        "2009": -10.5,
        "2010": -9.8,
        "2011": -8.2,
        "2012": -7.1,
        "later years": -30.0,
        "total minimum payments required": -77.6,
    },
}

# All period labels in canonical order
PERIOD_LABELS = list(OPERATING_PAYMENTS.keys())


# -----------------------------------------------------------------------------
#  Helper functions
# -----------------------------------------------------------------------------

def _create_tables(cur: sqlite3.Cursor):
    """Create all tables used in the augmented schema."""
    # Meta table for periods (years / summary rows)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS LeasePeriods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_label TEXT UNIQUE NOT NULL,
            year_start INTEGER,
            year_end INTEGER
        )
    """)

    # Category lookup table (Operating, Finance, etc.)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS LeasePaymentCategories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT UNIQUE NOT NULL
        )
    """)

    # Fact table storing the amounts
    cur.execute("""
        CREATE TABLE IF NOT EXISTS LeasePayments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lease_period_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (lease_period_id) REFERENCES LeasePeriods(id),
            FOREIGN KEY (category_id)    REFERENCES LeasePaymentCategories(id)
        )
    """)

    # Small, unrelated distraction table (not needed for the answer)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT UNIQUE NOT NULL,
            headquarters TEXT
        )
    """)


def _populate_periods(cur: sqlite3.Cursor) -> List[Tuple[str, int]]:
    """Insert rows into LeasePeriods and return [(label, id), ...]."""
    mapping = {}
    for label in PERIOD_LABELS:
        # Derive year range (simple heuristic: if label is a digit-only year)
        if label.isdigit():
            yr = int(label)
            year_start, year_end = yr, yr
        elif label == "later years":
            year_start, year_end = 2013, 9999  # arbitrary far future marker
        else:  # summary rows like total minimum
            year_start = year_end = None

        cur.execute(
            "INSERT OR IGNORE INTO LeasePeriods(period_label, year_start, year_end) VALUES (?,?,?)",
            (label, year_start, year_end),
        )
        cur.execute("SELECT id FROM LeasePeriods WHERE period_label = ?", (label,))
        mapping[label] = cur.fetchone()[0]
    return mapping  # dict label -> id


def _populate_categories(cur: sqlite3.Cursor) -> dict:
    categories = ["Operating", *DECOY_CATEGORIES.keys()]
    id_map = {}
    for cat in categories:
        cur.execute(
            "INSERT OR IGNORE INTO LeasePaymentCategories(category_name) VALUES (?)",
            (cat,),
        )
        cur.execute(
            "SELECT id FROM LeasePaymentCategories WHERE category_name = ?", (cat,)
        )
        id_map[cat] = cur.fetchone()[0]
    return id_map  # cat -> id


def _populate_payments(cur: sqlite3.Cursor, period_id_map: dict, category_id_map: dict):
    """Insert both ground-truth and decoy payment rows."""
    # Insert operating category rows (truthful data)
    for period_label, amount in OPERATING_PAYMENTS.items():
        cur.execute(
            """
            INSERT INTO LeasePayments(lease_period_id, category_id, amount_millions)
            VALUES (?,?,?)
            """,
            (period_id_map[period_label], category_id_map["Operating"], amount),
        )

    # Insert decoy categories
    for cat_name, period_values in DECOY_CATEGORIES.items():
        for period_label, amt in period_values.items():
            cur.execute(
                "INSERT INTO LeasePayments(lease_period_id, category_id, amount_millions) VALUES (?,?,?)",
                (period_id_map[period_label], category_id_map[cat_name], amt),
            )

    # Add a few extra random (non-periodic) companies just for noise
    companies = [
        ("Globex Corp.", "New York, NY"),
        ("Initech", "Austin, TX"),
        ("Vandelay Industries", "Queens, NY"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO Companies(company_name, headquarters) VALUES (?,?)",
        companies,
    )


# -----------------------------------------------------------------------------
#  Public entry point
# -----------------------------------------------------------------------------

def create_augmented_db(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Tear down existing schema for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS LeasePayments;
        DROP TABLE IF EXISTS LeasePaymentCategories;
        DROP TABLE IF EXISTS LeasePeriods;
        DROP TABLE IF EXISTS Companies;
        """
    )

    # Build new schema
    _create_tables(cur)

    # Populate dimensions and fact table
    period_ids = _populate_periods(cur)
    category_ids = _populate_categories(cur)
    _populate_payments(cur, period_ids, category_ids)

    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
#  CLI
# -----------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented sqlite database will be stored",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)