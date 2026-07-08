import argparse
import sqlite3
import random
import datetime

# ---------------------------------------------------------------------------
#  Augmented Synthetic Finance DB Generator
# ---------------------------------------------------------------------------
#  The goal of this generator is to create a richer schema compared with the
#  minimal one used in `synthetic_db_generator.py`.  The core data needed to
#  answer the task (rent obligations vs sub-lease income) is split over three
#  different tables and is mixed with additional, unrelated information to make
#  the reasoning path longer and the environment noisier.
# ---------------------------------------------------------------------------

#  Core data (amounts in millions)
CORE_LEASE_DATA = [
    ("2008", 323.9, -40.9, 283.0),
    ("2009", 300.9, -37.5, 263.4),
    ("2010", 267.7, -31.0, 236.7),
    ("2011", 233.7, -25.7, 208.0),
    ("2012", 197.9, -20.2, 177.7),
    ("2013 and thereafter", 871.0, -33.1, 837.9),
]

#  Helper: Generate some random, irrelevant obligations & incomes to act as
#  distractors (noise).
RANDOM_OBLIGATION_TYPES = [
    "equipment_lease",
    "vehicle_lease",
    "it_services",
    "maintenance",
]


def create_schema(cur):
    """Create all tables for the augmented schema."""
    # Drop if exist – allows re-running the generator.
    tables = [
        "periods",
        "obligations",
        "sublease_income",
        "misc_income",  # purely noisy table
        "lease_notes",   # textual notes per period
    ]
    for t in tables:
        cur.execute(f"DROP TABLE IF EXISTS {t}")

    # Master table for periods (one row per period).
    cur.execute(
        """
        CREATE TABLE periods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_name TEXT UNIQUE NOT NULL,
            start_year INTEGER,
            end_year INTEGER,
            remark TEXT
        )
        """
    )

    # Monetary obligations – could be of various types (noise + rent).
    cur.execute(
        """
        CREATE TABLE obligations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id INTEGER NOT NULL,
            obligation_type TEXT NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY (period_id) REFERENCES periods (id)
        )
        """
    )

    # Sub-lease income (only one relevant per period for this scenario).
    cur.execute(
        """
        CREATE TABLE sublease_income (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id INTEGER NOT NULL,
            income_source TEXT DEFAULT 'office_premises',
            amount REAL NOT NULL,
            FOREIGN KEY (period_id) REFERENCES periods (id)
        )
        """
    )

    # Completely irrelevant misc income – distractor.
    cur.execute(
        """
        CREATE TABLE misc_income (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY (period_id) REFERENCES periods (id)
        )
        """
    )

    # Some textual notes per period – noise.
    cur.execute(
        """
        CREATE TABLE lease_notes (
            period_id INTEGER PRIMARY KEY,
            note TEXT,
            FOREIGN KEY (period_id) REFERENCES periods (id)
        )
        """
    )


def populate_core_data(cur):
    """Insert the essential rows into periods / obligations / sublease_income."""
    for period_name, rent_obl, sublease_inc, _ in CORE_LEASE_DATA:
        # Derive start/end years (rough heuristic).
        if "and" in period_name:
            start_year = int(period_name.split()[0])
            end_year = start_year + 20  # arbitrary long horizon
        else:
            start_year = int(period_name)
            end_year = start_year

        cur.execute(
            "INSERT INTO periods (period_name, start_year, end_year, remark) VALUES (?, ?, ?, ?)",
            (period_name, start_year, end_year, "core period data"),
        )
        period_id = cur.lastrowid

        # Insert the relevant rent obligation as one obligation_type = 'rent'.
        cur.execute(
            "INSERT INTO obligations (period_id, obligation_type, amount) VALUES (?, ?, ?)",
            (period_id, "rent", rent_obl),
        )

        # Insert the sublease income.
        cur.execute(
            "INSERT INTO sublease_income (period_id, amount) VALUES (?, ?)",
            (period_id, sublease_inc),
        )

        # Add a generic note.
        cur.execute(
            "INSERT INTO lease_notes (period_id, note) VALUES (?, ?)",
            (period_id, f"Synthetic note generated on {datetime.date.today()}."),
        )

        # Populate noise obligations.
        for _ in range(random.randint(1, 3)):
            o_type = random.choice(RANDOM_OBLIGATION_TYPES)
            amount = round(random.uniform(10, 150), 1)
            cur.execute(
                "INSERT INTO obligations (period_id, obligation_type, amount) VALUES (?, ?, ?)",
                (period_id, o_type, amount),
            )

        # Populate some misc income noise
        for _ in range(random.randint(0, 2)):
            category = random.choice(["parking", "cafeteria", "advertising"])
            amount = round(random.uniform(1, 25), 1)
            cur.execute(
                "INSERT INTO misc_income (period_id, category, amount) VALUES (?, ?, ?)",
                (period_id, category, amount),
            )


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for lease commitments scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output SQLite database file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    create_schema(cur)
    populate_core_data(cur)

    conn.commit()
    conn.close()

    print(f"Augmented synthetic DB generated at {args.output}")


if __name__ == "__main__":
    # For deterministic noise across multiple runs.
    random.seed(42)
    main()
