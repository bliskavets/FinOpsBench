import argparse
import random
import sqlite3
from pathlib import Path


###########################################################################
# Augmented synthetic DB generator
# --------------------------------
# The goal of this *augmented* generator is to keep the core information
# that allows us to answer the question **yet** make the overall DB structure
# noisier and multi-table so that an agent has to take a longer path.
###########################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Wipe any pre-existing objects so the script remains idempotent.
    cur.executescript(
        """
        DROP TABLE IF EXISTS benefit_payment_details;
        DROP TABLE IF EXISTS periods;
        DROP TABLE IF EXISTS plan_types;
        """
    )

    # We split period information into its own dimension table so that the
    # agent needs to JOIN plan data with period meta-data.
    cur.executescript(
        """
        CREATE TABLE plan_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        -- Each row represents either a single calendar year (start_year=end_year)
        -- or an aggregated multi-year bucket (e.g. 2023-2027).
        CREATE TABLE periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            label       TEXT    NOT NULL UNIQUE,
            start_year  INTEGER NOT NULL,
            end_year    INTEGER NOT NULL,
            CHECK (start_year <= end_year)
        );

        -- A fact table: monetary amount for a specific plan *and* period.
        CREATE TABLE benefit_payment_details (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id    INTEGER NOT NULL,
            period_id  INTEGER NOT NULL,
            amount     REAL    NOT NULL,   -- in millions
            currency   TEXT    NOT NULL DEFAULT 'USD',
            FOREIGN KEY (plan_id)  REFERENCES plan_types(id),
            FOREIGN KEY (period_id) REFERENCES periods(id)
        );

        CREATE INDEX idx_bpd_plan_period ON benefit_payment_details(plan_id, period_id);
        """
    )
    conn.commit()


def _insert_periods(cur: sqlite3.Cursor):
    """Insert both granular *and* noisy period buckets."""
    # Core periods required to solve the task
    core_periods = [
        ("2018", 2018, 2018),
        ("2019", 2019, 2019),
        ("2020", 2020, 2020),
        ("2021", 2021, 2021),
        ("2022", 2022, 2022),
        ("2023_2027", 2023, 2027),
    ]

    # Add some unrelated / distracting buckets
    noise_periods = [
        ("2015_2017", 2015, 2017),
        ("2028", 2028, 2028),
        ("2029_2033", 2029, 2033),
    ]

    cur.executemany(
        "INSERT INTO periods(label, start_year, end_year) VALUES (?,?,?)",
        core_periods + noise_periods,
    )


def _insert_plan_types(cur: sqlite3.Cursor):
    """Insert the genuine plans plus a few decoys."""
    plans = [
        "qualified defined benefit pension plans",            # target
        "retiree medical and life insurance plans",          # genuine but not target
        "supplemental executive retirement plan",            # noise
        "deferred compensation savings plan"                 # noise
    ]
    cur.executemany("INSERT INTO plan_types(name) VALUES (?)", [(p,) for p in plans])


def _plan_id_map(cur: sqlite3.Cursor):
    cur.execute("SELECT id, name FROM plan_types")
    return {name: pid for pid, name in cur.fetchall()}


def _period_id_map(cur: sqlite3.Cursor):
    cur.execute("SELECT id, label FROM periods")
    return {label: pid for pid, label in cur.fetchall()}


def _insert_benefit_data(cur: sqlite3.Cursor):
    pid_map = _plan_id_map(cur)
    per_map = _period_id_map(cur)

    # --------------------------------------------------------------
    # Ground-truth data (in millions) for the *target* plan
    # --------------------------------------------------------------
    pension_data = {
        "2018": 2450,
        "2019": 2480,
        "2020": 2560,
        "2021": 2630,
        "2022": 2700,
        "2023_2027": 14200,
    }

    # Other genuine plan
    retiree_data = {
        "2018": 180,
        "2019": 180,
        "2020": 180,
        "2021": 180,
        "2022": 180,
        "2023_2027": 820,
    }

    # Random helper to generate plausible but irrelevant numbers
    def _rnd(lo=50, hi=3000):
        return round(random.uniform(lo, hi), 2)

    noise_data = {
        "2015_2017": _rnd(100, 500),
        "2018": _rnd(),
        "2019": _rnd(),
        "2020": _rnd(),
        "2021": _rnd(),
        "2022": _rnd(),
        "2023_2027": _rnd(500, 8000),
        "2028": _rnd(),
        "2029_2033": _rnd(1000, 15000),
    }

    rows = []
    # Target plan rows
    for lbl, amt in pension_data.items():
        rows.append((pid_map["qualified defined benefit pension plans"], per_map[lbl], amt))

    # Retiree plan rows
    for lbl, amt in retiree_data.items():
        rows.append((pid_map["retiree medical and life insurance plans"], per_map[lbl], amt))

    # Noise plans rows
    for noise_plan in (
        "supplemental executive retirement plan",
        "deferred compensation savings plan",
    ):
        for lbl, amt in noise_data.items():
            # Random slight jitter so that the same label has different numbers across plans
            jitter = random.uniform(-25, 25)
            rows.append((pid_map[noise_plan], per_map[lbl], max(1.0, amt + jitter)))

    cur.executemany(
        """
        INSERT INTO benefit_payment_details(plan_id, period_id, amount)
        VALUES (?,?,?)
        """,
        rows,
    )


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    _insert_periods(cur)
    _insert_plan_types(cur)
    _insert_benefit_data(cur)
    conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite DB with extra noise and structure."
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to the output SQLite database file."
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Write via a temporary file first to avoid partial writes if something fails.
    tmp_path = db_path.with_suffix(".tmp.db")
    if tmp_path.exists():
        tmp_path.unlink()

    conn = sqlite3.connect(str(tmp_path))
    try:
        create_schema(conn)
        populate_data(conn)
        conn.close()
        # Atomically move into place
        if db_path.exists():
            db_path.unlink()
        tmp_path.rename(db_path)
    finally:
        if conn:
            conn.close()
        if tmp_path.exists():
            tmp_path.unlink()


if __name__ == "__main__":
    main()
