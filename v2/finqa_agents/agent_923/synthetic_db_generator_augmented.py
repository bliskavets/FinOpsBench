import argparse
import sqlite3
from pathlib import Path
from random import randint, choice, uniform, sample
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a richer / noisier version of the SQLite database that still
contains the ground-truth information required to answer the question but
buries it inside a more realistic schema.  Irrelevant rows and extra
linked tables are introduced so that an agent needs to take additional
hops (e.g., SUM across detail rows) in order to obtain the correct
aggregate numbers used in the final answer.
"""

DB_FILENAME_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    """Create all tables needed for the augmented environment."""

    conn.executescript(
        """
        -- Master list of vendors we work with
        CREATE TABLE IF NOT EXISTS Vendors (
            vendor_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            vendor_name   TEXT NOT NULL UNIQUE
        );

        -- Categories for receivables (only a subset will be relevant)
        CREATE TABLE IF NOT EXISTS ReceivableCategories (
            category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT NOT NULL UNIQUE
        );

        -- Detailed non-trade receivable rows (multiple per date)
        CREATE TABLE IF NOT EXISTS NonTradeReceivablesDetailed (
            receivable_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            vendor_id       INTEGER NOT NULL,
            category_id     INTEGER NOT NULL,
            report_date     TEXT    NOT NULL,  -- ISO YYYY-MM-DD
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY (vendor_id) REFERENCES Vendors(vendor_id),
            FOREIGN KEY (category_id) REFERENCES ReceivableCategories(category_id)
        );

        -- Some irrelevant financial table (noise for the agent)
        CREATE TABLE IF NOT EXISTS OtherFinancials (
            entry_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date  TEXT NOT NULL,
            metric_name  TEXT NOT NULL,
            metric_value REAL NOT NULL
        );
        """
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

VENDORS = [
    "Pacific Assembly Ltd.",
    "Global Tech Manufacturing",
    "Delta Components",
    "Sunrise Plastics",
    "Evergreen Circuits",
]

CATEGORIES = [
    "ComponentSale",  # <-- the category that matters for our answer
    "RepairCredit",
    "Logistics",
]

# Ground-truth breakdown that will sum to the required totals ----------------
TRUTH_ROWS = [
    # (vendor_name, amount_2005, amount_2004)
    ("Pacific Assembly Ltd.",       200, 120),
    ("Global Tech Manufacturing",   150,  80),
    ("Delta Components",             67,  76),
]  # totals → 417 and 276


def _insert_vendors(conn: sqlite3.Connection) -> None:
    conn.executemany(
        "INSERT OR IGNORE INTO Vendors (vendor_name) VALUES (?);",
        [(v,) for v in VENDORS],
    )
    conn.commit()


def _insert_categories(conn: sqlite3.Connection) -> None:
    conn.executemany(
        "INSERT OR IGNORE INTO ReceivableCategories (category_name) VALUES (?);",
        [(c,) for c in CATEGORIES],
    )
    conn.commit()


def _get_vendor_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT vendor_id FROM Vendors WHERE vendor_name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Vendor not found: {name}")
    return row[0]


def _get_category_id(conn: sqlite3.Connection, category: str) -> int:
    cur = conn.execute("SELECT category_id FROM ReceivableCategories WHERE category_name = ?;", (category,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Category not found: {category}")
    return row[0]


def _populate_truth_receivables(conn: sqlite3.Connection) -> None:
    """Insert the detailed rows that form the ground truth totals."""

    cat_id = _get_category_id(conn, "ComponentSale")
    rows = []
    for vendor_name, amt_2005, amt_2004 in TRUTH_ROWS:
        vid = _get_vendor_id(conn, vendor_name)
        rows.extend([
            (vid, cat_id, "2005-09-24", amt_2005),
            (vid, cat_id, "2004-09-25", amt_2004),
        ])

    conn.executemany(
        """
        INSERT INTO NonTradeReceivablesDetailed
              (vendor_id, category_id, report_date, amount_millions)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


def _populate_noise_receivables(conn: sqlite3.Connection) -> None:
    """Insert extra rows that are not relevant to the final answer."""

    # Create some random dates within a 2-year window before 2005
    def random_date(start: datetime, end: datetime) -> str:
        delta = end - start
        random_days = randint(0, delta.days)
        return (start + timedelta(days=random_days)).strftime("%Y-%m-%d")

    start_date = datetime(2003, 1, 1)
    end_date = datetime(2005, 12, 31)

    cat_ids = [ _get_category_id(conn, c) for c in CATEGORIES ]
    vendor_ids = [ _get_vendor_id(conn, v) for v in VENDORS ]

    noise_rows = []
    for _ in range(150):  # 150 noisy rows
        noise_rows.append(
            (
                choice(vendor_ids),
                choice(cat_ids),
                random_date(start_date, end_date),
                randint(5, 120)  # random small/medium amounts
            )
        )

    conn.executemany(
        """
        INSERT INTO NonTradeReceivablesDetailed
              (vendor_id, category_id, report_date, amount_millions)
        VALUES (?, ?, ?, ?);
        """,
        noise_rows,
    )
    conn.commit()


def _populate_other_financials(conn: sqlite3.Connection) -> None:
    """Insert irrelevant metrics to add schema noise."""

    metrics = ["InventoryTurnover", "DaysSalesOutstanding", "QuickRatio", "CurrentRatio"]
    dates = [
        "2003-09-27", "2004-09-25", "2005-09-24", "2006-09-30",
        "2004-03-27", "2005-03-26",
    ]
    entries = [
        (d, m, round(uniform(0.5, 5.0), 2))
        for d in dates
        for m in sample(metrics, k=len(metrics))
    ]
    conn.executemany(
        "INSERT INTO OtherFinancials (report_date, metric_name, metric_value) VALUES (?, ?, ?);",
        entries,
    )
    conn.commit()

# ---------------------------------------------------------------------------
# Main generation logic
# ---------------------------------------------------------------------------

def generate_database(db_path: Path) -> None:
    """Create the SQLite DB at the given path and populate it with data."""
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Create / connect to DB
    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        _insert_vendors(conn)
        _insert_categories(conn)
        _populate_truth_receivables(conn)
        _populate_noise_receivables(conn)
        _populate_other_financials(conn)

    print(f"Augmented synthetic finance DB written to {db_path.resolve()}")

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database for the QA task."
    )
    parser.add_argument(
        "--output",
        default=DB_FILENAME_DEFAULT,
        help="Path where the SQLite DB will be saved.",
    )
    args = parser.parse_args()

    generate_database(Path(args.output))


if __name__ == "__main__":
    main()
