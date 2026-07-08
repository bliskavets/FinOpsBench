import argparse
import os
import random
import sqlite3
from datetime import datetime

"""
synthetic_db_generator_augmented.py
-------------------------------------------------------------
Creates a *richer* SQLite database than the minimal version that
is just sufficient (but not too easy) for an agent to answer the
question

    "As of December 31, 2015 what percent of the total minimum
     lease payments was due in 2016?"

Enhancements over the baseline DB include:
  • Normalised schema (year / lease-type dimension tables)
  • Additional, distracting lease types (e.g., "short-term",
    "finance") which are NOT required for the answer
  • A per-year table plus a separate summary table that stores
    *multiple* categories of figures ("total_minimum_payments",
    "present_value", etc.).  Only one specific category is useful.
  • Some irrelevant tables (e.g., lease_assets) to increase the
    search space.

Despite the added complexity, the critical data points remain
accessible through relational joins.
-------------------------------------------------------------"""

DB_FILENAME_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create/overwrite the SQLite DB file and return a connection."""
    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    # Overwrite if it already exists (keeping environments reproducible)
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Dimension tables -------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE years (
            year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            label   TEXT UNIQUE NOT NULL  -- e.g. "2016", "later years"
        );

        CREATE TABLE lease_types (
            lease_type_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT UNIQUE NOT NULL  -- e.g. operating / capital
        );
        """
    )

    # Fact tables ------------------------------------------------------------
    cur.executescript(
        """
        -- Granular payment commitments per year/lease-type (amount in millions)
        CREATE TABLE lease_payments (
            payment_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id        INTEGER NOT NULL,
            lease_type_id  INTEGER NOT NULL,
            amount_mn      REAL    NOT NULL,
            FOREIGN KEY (year_id)       REFERENCES years(year_id),
            FOREIGN KEY (lease_type_id) REFERENCES lease_types(lease_type_id)
        );

        -- Summary information.  A lease_type can have multiple aggregate
        -- metrics, only one of which (“total_minimum_payments”) matters for
        -- the benchmark question.
        CREATE TABLE payment_summary (
            summary_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            lease_type_id  INTEGER NOT NULL,
            category       TEXT    NOT NULL,  -- e.g. total_minimum_payments
            amount_mn      REAL    NOT NULL,
            generated_ts   TEXT    NOT NULL,  -- ISO timestamp for flavour
            FOREIGN KEY (lease_type_id) REFERENCES lease_types(lease_type_id)
        );
        """
    )

    # A totally irrelevant table meant to distract the agent ---------------
    cur.execute(
        """
        CREATE TABLE lease_assets (
            asset_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            class          TEXT    NOT NULL,
            lease_type_id  INTEGER NOT NULL,
            proportion     REAL    NOT NULL,  -- percent of that asset class
            FOREIGN KEY (lease_type_id) REFERENCES lease_types(lease_type_id)
        );
        """
    )

    conn.commit()


def populate_dimensions(conn: sqlite3.Connection):
    """Populate the dimension tables (years & lease types)."""
    cur = conn.cursor()

    # Years we care about + a few extras
    year_labels = [
        "2015", "2016", "2017", "2018", "2019", "2020", "later years", "2021", "2022"
    ]
    cur.executemany("INSERT INTO years (label) VALUES (?);", [(y,) for y in year_labels])

    # Lease types: required + distracting extras
    lease_type_names = ["operating", "capital", "short-term", "finance"]
    cur.executemany("INSERT INTO lease_types (name) VALUES (?);", [(n,) for n in lease_type_names])

    conn.commit()


def _get_year_id(cur: sqlite3.Cursor, year_label: str) -> int:
    cur.execute("SELECT year_id FROM years WHERE label = ?;", (year_label,))
    return cur.fetchone()[0]


def _get_lease_type_id(cur: sqlite3.Cursor, lease_type_name: str) -> int:
    cur.execute("SELECT lease_type_id FROM lease_types WHERE name = ?;", (lease_type_name,))
    return cur.fetchone()[0]


def populate_fact_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1) lease_payments  (actual schedule, millions)
    # ---------------------------------------------------------------------
    payments_core = {
        "2016":        {"operating": 491, "capital": 217},
        "2017":        {"operating": 446, "capital": 220},
        "2018":        {"operating": 371, "capital": 198},
        "2019":        {"operating": 339, "capital": 184},
        "2020":        {"operating": 282, "capital": 193},
        "later years": {"operating": 1501, "capital": 575},
    }

    # Insert the *relevant* operating & capital rows
    entries = []
    for year_label, type_dict in payments_core.items():
        for lt_name, amount in type_dict.items():
            year_id = _get_year_id(cur, year_label)
            lt_id   = _get_lease_type_id(cur, lt_name)
            entries.append((year_id, lt_id, amount))

    # Add some irrelevant rows for extra lease types (short-term / finance)
    distracting_lt = ["short-term", "finance"]
    random.seed(42)
    for year_label in ["2016", "2017", "2018", "2019", "2020", "later years"]:
        for lt_name in distracting_lt:
            year_id = _get_year_id(cur, year_label)
            lt_id   = _get_lease_type_id(cur, lt_name)
            amount  = random.randint(10, 150)  # arbitrary, irrelevant figure
            entries.append((year_id, lt_id, amount))

    cur.executemany(
        "INSERT INTO lease_payments (year_id, lease_type_id, amount_mn) VALUES (?, ?, ?);",
        entries,
    )

    # ---------------------------------------------------------------------
    # 2) payment_summary  (aggregate figures per lease-type & category)
    # ---------------------------------------------------------------------
    summary_rows = []

    # Only the category "total_minimum_payments" is required for the task
    totals = {"operating": 3430, "capital": 1587}
    timestamp = datetime.utcnow().isoformat(timespec="seconds")
    for lt_name, amount in totals.items():
        lt_id = _get_lease_type_id(cur, lt_name)
        summary_rows.append((lt_id, "total_minimum_payments", amount, timestamp))

    # Add some *other* categories (more noise)
    for lt_name in ["operating", "capital"]:
        lt_id = _get_lease_type_id(cur, lt_name)
        # Example other metrics that are *not* used in the calculation
        for category in ["present_value", "interest_component"]:
            fake_amount = round(totals[lt_name] * random.uniform(0.5, 0.95), 2)
            summary_rows.append((lt_id, category, fake_amount, timestamp))

    cur.executemany(
        """
        INSERT INTO payment_summary (lease_type_id, category, amount_mn, generated_ts)
        VALUES (?, ?, ?, ?);
        """,
        summary_rows,
    )

    # ---------------------------------------------------------------------
    # 3) lease_assets (completely irrelevant)
    # ---------------------------------------------------------------------
    asset_classes = ["locomotive", "freight car", "equipment"]
    asset_rows = []
    for lt_name in ["operating", "capital", "short-term", "finance"]:
        lt_id = _get_lease_type_id(cur, lt_name)
        for cls in asset_classes:
            proportion = round(random.uniform(5, 70), 1)
            asset_rows.append((cls, lt_id, proportion))

    cur.executemany(
        "INSERT INTO lease_assets (class, lease_type_id, proportion) VALUES (?, ?, ?);",
        asset_rows,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate a *richer* synthetic finance DB for the lease-percentage question"
    )
    parser.add_argument(
        "--output",
        default=DB_FILENAME_DEFAULT,
        help="Path to the SQLite database file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_dimensions(conn)
        populate_fact_tables(conn)
    finally:
        conn.close()

    print(f"Augmented synthetic database created at {os.path.abspath(args.output)}")


if __name__ == "__main__":
    main()
