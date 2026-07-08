import argparse
import sqlite3
from pathlib import Path
import random

"""synthetic_db_generator_augmented.py

This augmented generator builds a **richer** SQLite database than the original
`synthetic_db_generator.py`.  It splits the data over multiple tables and adds
extra, irrelevant entities meant to distract an agent.  Nevertheless, the
information needed to solve the target question is still present and reachable
(via several hops).

Database layout (all monetary figures are *millions of U.S. dollars*):

1. fiscal_periods
   id            INTEGER  primary-key autoincrement
   label         TEXT     unique – e.g. "fiscal 2021"
   sort_order    INTEGER  for chronology; not required for the task but handy
   is_aggregate  INTEGER  1 if the row represents an aggregate period such as
                          "total noncancelable future lease commitments"

2. lease_commitments
   id               INTEGER  primary-key autoincrement
   period_id        INTEGER  foreign key → fiscal_periods.id
   commitment_type  TEXT     "operating" | "capital"
   amount_mil       REAL

3. guarantee_commitments   (distractor table – *not* required by the answer)
   id            INTEGER  primary-key autoincrement
   period_id     INTEGER  foreign key → fiscal_periods.id
   guarantee_type TEXT    arbitrary text
   amount_mil    REAL

The generator inserts the real numbers disclosed in the scenario plus several
synthetic rows that are irrelevant for the computation but increase the search
space.
"""

# ---------------------------------------------------------------------------
# Source data required for the answer
# ---------------------------------------------------------------------------

REAL_LEASE_DATA = [
    # (label, operating_mil, capital_mil)
    ("fiscal 2020", 120.0, 0.2),
    ("fiscal 2021", 101.7, 0.1),
    ("fiscal 2022", 85.0, 0.0),
    ("fiscal 2023", 63.8, 0.0),
    ("fiscal 2024", 49.1, 0.0),
    ("after fiscal 2024", 63.0, 0.0),
    ("total noncancelable future lease commitments", 482.6, 0.3),
]

# ---------------------------------------------------------------------------
# Extra synthetic data that is *not* needed to answer the question.  These rows
# are intended to mislead simplistic strategies.
# ---------------------------------------------------------------------------

ADDITIONAL_PERIODS = [
    ("fiscal 2025", 42.0, 0.0),
    ("fiscal 2026", 38.0, 0.0),
    ("total non-GAAP commitments", 999.9, 999.9),  # red-herring aggregate
]

# Random guarantee (distractor) data – amounts & periods are irrelevant.
GUARANTEE_TYPES = ["subsidiary-debt", "affiliate-debt", "supplier-credit"]
random.seed(1337)


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor):
    """Create all required tables."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS guarantee_commitments;
        DROP TABLE IF EXISTS lease_commitments;
        DROP TABLE IF EXISTS fiscal_periods;

        CREATE TABLE fiscal_periods (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            label         TEXT UNIQUE NOT NULL,
            sort_order    INTEGER NOT NULL,
            is_aggregate  INTEGER DEFAULT 0     -- 0 = False, 1 = True
        );

        CREATE TABLE lease_commitments (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id        INTEGER NOT NULL,
            commitment_type  TEXT CHECK(commitment_type IN ('operating','capital')),
            amount_mil       REAL NOT NULL,
            FOREIGN KEY(period_id) REFERENCES fiscal_periods(id)
        );

        CREATE TABLE guarantee_commitments (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id      INTEGER NOT NULL,
            guarantee_type TEXT NOT NULL,
            amount_mil     REAL NOT NULL,
            FOREIGN KEY(period_id) REFERENCES fiscal_periods(id)
        );
        """
    )


def insert_fiscal_periods(cur: sqlite3.Cursor):
    """Insert both real and additional fiscal periods into `fiscal_periods`."""
    all_periods = REAL_LEASE_DATA + ADDITIONAL_PERIODS
    sort_order = 1
    for label, _, _ in all_periods:
        is_agg = 1 if "total" in label.lower() else 0
        cur.execute(
            "INSERT INTO fiscal_periods (label, sort_order, is_aggregate) VALUES (?,?,?)",
            (label, sort_order, is_agg),
        )
        sort_order += 1


def insert_lease_commitments(cur: sqlite3.Cursor):
    """Populate `lease_commitments` rows for every period in fiscal_periods."""
    # fetch mapping label -> id
    cur.execute("SELECT id, label FROM fiscal_periods")
    label_to_id = {label: pid for pid, label in cur.fetchall()}

    for label, op_mil, cap_mil in REAL_LEASE_DATA + ADDITIONAL_PERIODS:
        pid = label_to_id[label]
        # operating row
        cur.execute(
            "INSERT INTO lease_commitments (period_id, commitment_type, amount_mil) VALUES (?,?,?)",
            (pid, "operating", op_mil),
        )
        # capital row (store ‘0.0’ even when absent for schema consistency)
        cur.execute(
            "INSERT INTO lease_commitments (period_id, commitment_type, amount_mil) VALUES (?,?,?)",
            (pid, "capital", cap_mil),
        )


def insert_guarantee_commitments(cur: sqlite3.Cursor):
    """Insert a handful of random guarantee commitments (pure distractors)."""
    cur.execute("SELECT id FROM fiscal_periods WHERE is_aggregate = 0")
    period_ids = [row[0] for row in cur.fetchall()]
    for _ in range(25):
        pid = random.choice(period_ids)
        g_type = random.choice(GUARANTEE_TYPES)
        amt = round(random.uniform(10.0, 750.0), 1)
        cur.execute(
            "INSERT INTO guarantee_commitments (period_id, guarantee_type, amount_mil) VALUES (?,?,?)",
            (pid, g_type, amt),
        )


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def create_db(path: Path):
    """Create the augmented SQLite database at *path*."""
    conn = sqlite3.connect(str(path))
    cur = conn.cursor()

    create_schema(cur)
    insert_fiscal_periods(cur)
    insert_lease_commitments(cur)
    insert_guarantee_commitments(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_db(db_path)
    print(f"Augmented synthetic finance database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
