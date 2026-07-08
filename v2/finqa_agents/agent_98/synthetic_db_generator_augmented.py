import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic (augmented) finance database generator
# -----------------------------------------------------------------------------
#  The goal of this augmented version is to increase the schema complexity and
#  add additional — mostly irrelevant — data that could mis-lead an agent while
#  still keeping the ground-truth information accessible via a multi-hop path.
# -----------------------------------------------------------------------------

# Helper ----------------------------------------------------------------------


def maybe_remove(path: Path):
    """Remove the database file if it already exists (to start fresh)."""
    if path.exists():
        path.unlink()


# Core ------------------------------------------------------------------------


def create_schema(cur: sqlite3.Cursor):
    """Create all tables that will be part of the augmented environment."""

    # Obligation related tables ------------------------------------------------
    cur.execute(
        """
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE obligations_summary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            total_amount REAL NOT NULL,           -- in millions
            FOREIGN KEY(category_id) REFERENCES categories(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE obligation_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            obligation_id INTEGER NOT NULL,
            period_bucket TEXT NOT NULL,          -- e.g. '<1', '1-3', '4-5', '>5'
            amount REAL NOT NULL,                 -- in millions
            FOREIGN KEY(obligation_id) REFERENCES obligations_summary(id)
        )
        """
    )

    # Aggregate totals (just a single-row helper table) -----------------------
    cur.execute(
        """
        CREATE TABLE totals (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            description TEXT UNIQUE,
            amount REAL NOT NULL                 -- in millions
        )
        """
    )

    # Completely unrelated (distractor) tables ---------------------------------
    cur.execute(
        """
        CREATE TABLE inventory_financing (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vendor TEXT,
            facility_limit REAL,
            outstanding_balance REAL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE debt_issuances (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            issuance_date TEXT,
            principal REAL,
            rate REAL,
            maturity_year INTEGER
        )
        """
    )


# -----------------------------------------------------------------------------
# Data population helpers
# -----------------------------------------------------------------------------


def insert_categories(cur: sqlite3.Cursor):
    """Insert both relevant and irrelevant obligation categories."""

    categories = [
        # Relevant (appear in the disclosure)
        "term loan",
        "kelway term loan",
        "senior notes due 2022",
        "senior notes due 2023",
        "senior notes due 2024",
        "operating leases",
        "asset retirement obligations",
        # Irrelevant distractors (do *not* belong to the contractual obligations table)
        "software subscriptions",
        "maintenance contracts",
        "data-center hosting",
    ]

    cur.executemany("INSERT INTO categories (name) VALUES (?)", [(c,) for c in categories])


# The granular payment schedule copied from the SEC disclosure ----------------
PAYMENT_BUCKETS = ["<1", "1-3", "4-5", ">5"]

def insert_obligations(cur: sqlite3.Cursor):
    """Populate obligations_summary and obligation_payments with realistic values."""

    # Helper to fetch category id quickly
    cat_id_stmt = "SELECT id FROM categories WHERE name = ?"

    def cat_id(name: str) -> int:
        (cid,) = cur.execute(cat_id_stmt, (name,)).fetchone()
        return cid

    # Relevant obligations ----------------------------------------------------
    obligations_data = {
        "term loan": {
            "total": 1703.4,
            "buckets": {"<1": 63.9, "1-3": 126.3, "4-5": 1513.2, ">5": 0.0},
        },
        "kelway term loan": {
            "total": 90.9,
            "buckets": {"<1": 13.5, "1-3": 77.4, "4-5": 0.0, ">5": 0.0},
        },
        "senior notes due 2022": {
            "total": 852.0,
            "buckets": {"<1": 36.0, "1-3": 72.0, "4-5": 72.0, ">5": 672.0},
        },
        "senior notes due 2023": {
            "total": 735.1,
            "buckets": {"<1": 26.3, "1-3": 52.5, "4-5": 52.5, ">5": 603.8},
        },
        "senior notes due 2024": {
            "total": 859.7,
            "buckets": {"<1": 31.6, "1-3": 63.3, "4-5": 63.3, ">5": 701.5},
        },
        "operating leases": {
            "total": 143.2,
            "buckets": {"<1": 22.5, "1-3": 41.7, "4-5": 37.1, ">5": 41.9},
        },
        "asset retirement obligations": {
            "total": 1.8,
            "buckets": {"<1": 0.8, "1-3": 0.5, "4-5": 0.3, ">5": 0.2},
        },
    }

    # Irrelevant distractor obligations --------------------------------------
    # These will *not* be included in the aggregate total (to keep the true
    # total consistent with the disclosure) but they can still mis-lead.
    distractions = {
        "software subscriptions": 52.0,
        "maintenance contracts": 74.5,
        "data-center hosting": 61.3,
    }

    # Insert relevant obligations first (with granular buckets) ---------------
    for category, info in obligations_data.items():
        cid = cat_id(category)
        cur.execute(
            "INSERT INTO obligations_summary (category_id, total_amount) VALUES (?, ?)",
            (cid, info["total"]),
        )
        obligation_id = cur.lastrowid
        # now buckets
        for bucket, amount in info["buckets"].items():
            cur.execute(
                "INSERT INTO obligation_payments (obligation_id, period_bucket, amount) VALUES (?, ?, ?)",
                (obligation_id, bucket, amount),
            )

    # Insert distraction obligations (only summary level, no payment schedule)
    for category, amount in distractions.items():
        cid = cat_id(category)
        cur.execute(
            "INSERT INTO obligations_summary (category_id, total_amount) VALUES (?, ?)",
            (cid, amount),
        )

    # Finally, insert the official total (taken straight from the SEC table)
    cur.execute(
        "INSERT INTO totals (id, description, amount) VALUES (1, 'contractual obligations total', 4386.1)"
    )


# Populate unrelated tables with arbitrary data -------------------------------


def insert_distractor_tables(cur: sqlite3.Cursor):
    # inventory_financing (random sample rows)
    inventory_rows = [
        ("TechVendor A", 300.0, 145.0),
        ("ComponentSupplier B", 150.0, 80.5),
        ("PeripheralSource C", 75.0, 20.1),
    ]
    cur.executemany(
        "INSERT INTO inventory_financing (vendor, facility_limit, outstanding_balance) VALUES (?,?,?)",
        inventory_rows,
    )

    # debt_issuances (random sample rows)
    debt_rows = [
        ("2015-03-03", 525.0, 5.0, 2023),
        ("2015-04-02", 503.9, 8.5, 2019),
    ]
    cur.executemany(
        "INSERT INTO debt_issuances (issuance_date, principal, rate, maturity_year) VALUES (?,?,?,?)",
        debt_rows,
    )


# Main entry ------------------------------------------------------------------


def create_database(db_path: Path):
    maybe_remove(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    insert_categories(cur)
    insert_obligations(cur)
    insert_distractor_tables(cur)

    conn.commit()
    conn.close()


# CLI -------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the sqlite database should be written.",
    )
    args = parser.parse_args()

    create_database(Path(args.output))


if __name__ == "__main__":
    main()
