import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the database generator expands the minimal schema
into a more realistic, multi-table relational model that mimics how lease
obligations could be stored in a corporate data-warehouse system.  The goal is
three-fold:

1.  Preserve the **ground-truth path** that leads to the correct answer for the
    original question ("What percentage of future minimum rental payments are
    due in 2018 for The Goldman Sachs Group, Inc. as of 2016?").  In the new
    schema this translates into the *2016 lease snapshot* for Goldman Sachs.

2.  Introduce **additional hops**:  the relevant figures are now stored two
    joins away from the company record instead of residing in a single table.

3.  Populate the DB with **distractor records** (other companies, other years,
    multiple snapshots per company) so that agents must select the appropriate
    dimensions rather than operating on the first row they encounter.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Table 1: List of distinct companies.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL UNIQUE
        );
        """
    )

    # Table 2: A *lease_snapshot* is a point-in-time capture of the future lease
    # payment schedule that a company discloses (e.g. in the Form 10-K).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_snapshots (
            snapshot_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id    INTEGER NOT NULL,
            as_of_year    INTEGER NOT NULL,      -- e.g. 2016
            currency      TEXT    NOT NULL,      -- keep things realistic
            notes         TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )

    # Table 3: Individual period amounts that belong to a snapshot.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lease_period_payments (
            payment_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_id   INTEGER NOT NULL,
            period_label  TEXT    NOT NULL,      -- e.g. "2018" or "2022 – thereafter"
            amount_mn     REAL    NOT NULL,      -- numeric value, millions USD
            FOREIGN KEY (snapshot_id) REFERENCES lease_snapshots(snapshot_id)
        );
        """
    )

    conn.commit()


def _insert_company(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO companies (name) VALUES (?);", (name,))
    cur.execute("SELECT company_id FROM companies WHERE name = ?;", (name,))
    return cur.fetchone()[0]


def _insert_snapshot(cur: sqlite3.Cursor, company_id: int, as_of_year: int, currency: str, notes: str) -> int:
    cur.execute(
        """
        INSERT INTO lease_snapshots (company_id, as_of_year, currency, notes)
        VALUES (?, ?, ?, ?);
        """,
        (company_id, as_of_year, currency, notes),
    )
    return cur.lastrowid


def _insert_periods(cur: sqlite3.Cursor, snapshot_id: int, rows: List[Tuple[str, float]]):
    cur.executemany(
        """
        INSERT INTO lease_period_payments (snapshot_id, period_label, amount_mn)
        VALUES (?, ?, ?);
        """,
        [(snapshot_id, lbl, amt) for (lbl, amt) in rows],
    )


# ---------------------------------------------------------------------------
# Ground-truth data for Goldman Sachs (the rows that matter for the answer)
# ---------------------------------------------------------------------------
GOLDMAN_PERIOD_ROWS = [
    ("2017",               290.0),
    ("2018",               282.0),
    ("2019",               238.0),
    ("2020",               206.0),
    ("2021",               159.0),
    ("2022 – thereafter",  766.0),
    ("total",             1941.0),
]


# ---------------------------------------------------------------------------
# Synthetic/distractor generator helpers
# ---------------------------------------------------------------------------

def _generate_random_period_rows() -> List[Tuple[str, float]]:
    """Return a *plausible-looking* payment schedule for a distractor record."""
    years = ["2017", "2018", "2019", "2020", "2021"]
    tail_label = "2022 – thereafter"

    # Start with a random baseline (between 100 and 400) and decay it a bit per year
    baseline = random.uniform(100, 400)
    decay_factor = random.uniform(0.80, 0.95)

    rows = []
    running = baseline
    total = 0.0
    for yr in years:
        running *= decay_factor  # gradual decline
        amt = round(running, 2)
        total += amt
        rows.append((yr, amt))

    # Long-tail period gets a chunk between 500 and 800
    tail_amt = round(random.uniform(500, 800), 2)
    total += tail_amt
    rows.append((tail_label, tail_amt))

    rows.append(("total", round(total, 2)))
    return rows


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start from a clean slate each time

    conn = sqlite3.connect(db_path)
    _create_schema(conn)
    cur = conn.cursor()

    # 1) Insert The Goldman Sachs Group, Inc.  – our *target* data set
    goldman_id = _insert_company(cur, "The Goldman Sachs Group, Inc.")
    gs_snapshot_2016 = _insert_snapshot(
        cur,
        goldman_id,
        as_of_year=2016,
        currency="USD",
        notes="Data sourced from 2016 10-K filing",
    )
    _insert_periods(cur, gs_snapshot_2016, GOLDMAN_PERIOD_ROWS)

    # 2) Add a second snapshot for Goldman (2015) to act as a distractor
    gs_snapshot_2015 = _insert_snapshot(
        cur,
        goldman_id,
        as_of_year=2015,
        currency="USD",
        notes="Older snapshot – distractor",
    )
    _insert_periods(cur, gs_snapshot_2015, _generate_random_period_rows())

    # 3) Insert several other companies with multiple snapshots each
    other_companies = [
        "JPMorgan Chase & Co.",
        "Morgan Stanley",
        "Citigroup Inc.",
        "Bank of America Corporation",
    ]
    years_per_company = [2015, 2016, 2017]

    for comp_name in other_companies:
        c_id = _insert_company(cur, comp_name)
        for yr in years_per_company:
            snap_id = _insert_snapshot(
                cur,
                c_id,
                as_of_year=yr,
                currency="USD",
                notes="Synthetic distractor snapshot",
            )
            _insert_periods(cur, snap_id, _generate_random_period_rows())

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database containing lease payment schedules.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_file = Path(args.output)
    db_file.parent.mkdir(parents=True, exist_ok=True)

    create_augmented_database(db_file)
