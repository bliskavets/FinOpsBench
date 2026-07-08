import argparse
import sqlite3
import random
from pathlib import Path

"""
Augmented Synthetic DB Generator
--------------------------------
This version normalises the equity-compensation table into two related tables
(plan_categories and plan_metrics) and adds a considerable amount of extra
rows / years / categories whose data are irrelevant to the target question in
order to increase the reasoning depth required of an LLM agent.

Bug-fix notes
~~~~~~~~~~~~~
The previous revision defined `plan_metrics.metric_value` with a `NOT NULL`
constraint yet attempted to insert `NULL` (Python ``None``) for the
*weighted-avg-exercise-price* of TERMINATED plans.  This triggered an
``sqlite3.IntegrityError`` at population time.

The constraint has been relaxed (NULL now allowed) so the generator runs
successfully while still preserving referential integrity.
"""

RNG = random.Random(42)  # deterministic seed for reproducibility

APPROVED_CAT = "equity compensation plans approved by security holders"
NOT_APPROVED_CAT = "equity compensation plans not approved by security holders"
TERMINATED_CAT = "equity compensation plans terminated"

FISCAL_YEARS = [2007, 2008, 2009, 2010, 2011]

def build_schema(cur: sqlite3.Cursor) -> None:
    """Create the database schema (normalised)."""

    # Drop old tables if they exist for idempotency
    cur.execute("DROP TABLE IF EXISTS plan_metrics")
    cur.execute("DROP TABLE IF EXISTS plan_categories")

    # Master table – one row per category
    cur.execute(
        """
        CREATE TABLE plan_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_category TEXT UNIQUE NOT NULL,
            approval_status TEXT NOT NULL,      -- approved / not approved / terminated
            inception_year INTEGER              -- first year plan was adopted
        )
        """
    )

    # Child table – one metric per year per category
    cur.execute(
        """
        CREATE TABLE plan_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_category_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,          -- e.g., shares_to_be_issued
            metric_value REAL,                 -- may be NULL (fixes earlier NOT NULL bug)
            FOREIGN KEY (plan_category_id) REFERENCES plan_categories(id)
        )
        """
    )


def insert_base_categories(cur: sqlite3.Cursor) -> None:
    """Insert the three high-level categories we care about (plus decoy)."""
    rows = [
        (APPROVED_CAT, "approved", 1997),
        (NOT_APPROVED_CAT, "not approved", 2001),
        (TERMINATED_CAT, "terminated", 1995),
    ]
    cur.executemany(
        "INSERT INTO plan_categories (plan_category, approval_status, inception_year) VALUES (?, ?, ?)",
        rows,
    )


def _rnd_int(low: int, high: int) -> int:
    """Deterministic pseudo-random integer helper."""
    return RNG.randint(low, high)


def populate_metrics(cur: sqlite3.Cursor) -> None:
    """Populate the plan_metrics table with ground-truth and distractor data."""

    # Map category string -> id for FK usage
    cur.execute("SELECT id, plan_category FROM plan_categories")
    cat_map = {row[1]: row[0] for row in cur.fetchall()}

    metric_rows = []

    # Ground-truth data for fiscal year 2009 (required for the QA task)
    metric_rows.extend([
        (cat_map[APPROVED_CAT], 2009, "shares_to_be_issued", 34_317_386),
        (cat_map[APPROVED_CAT], 2009, "securities_remaining", 52_359_299),
        (cat_map[APPROVED_CAT], 2009, "weighted_avg_exercise_price", 16.11),
        (cat_map[NOT_APPROVED_CAT], 2009, "shares_to_be_issued", 612_500),
        (cat_map[NOT_APPROVED_CAT], 2009, "securities_remaining", 2_014),
        (cat_map[NOT_APPROVED_CAT], 2009, "weighted_avg_exercise_price", 27.53),
    ])

    # Additional (irrelevant) data for other fiscal years to add noise
    for fy in FISCAL_YEARS:
        if fy == 2009:
            continue  # already inserted

        # Approved category
        metric_rows.extend([
            (cat_map[APPROVED_CAT], fy, "shares_to_be_issued", _rnd_int(20_000_000, 40_000_000)),
            (cat_map[APPROVED_CAT], fy, "securities_remaining", _rnd_int(30_000_000, 60_000_000)),
            (cat_map[APPROVED_CAT], fy, "weighted_avg_exercise_price", round(RNG.uniform(10.0, 30.0), 2)),
        ])

        # Not-approved category
        metric_rows.extend([
            (cat_map[NOT_APPROVED_CAT], fy, "shares_to_be_issued", _rnd_int(400_000, 800_000)),
            (cat_map[NOT_APPROVED_CAT], fy, "securities_remaining", _rnd_int(1_000, 5_000)),
            (cat_map[NOT_APPROVED_CAT], fy, "weighted_avg_exercise_price", round(RNG.uniform(20.0, 35.0), 2)),
        ])

        # Terminated category – filled with mostly useless data
        metric_rows.extend([
            (cat_map[TERMINATED_CAT], fy, "shares_to_be_issued", _rnd_int(0, 100_000)),
            (cat_map[TERMINATED_CAT], fy, "securities_remaining", 0),
            # Weighted avg price not meaningful for terminated plans; leave NULL
            (cat_map[TERMINATED_CAT], fy, "weighted_avg_exercise_price", None),
        ])

    cur.executemany(
        "INSERT INTO plan_metrics (plan_category_id, fiscal_year, metric_name, metric_value) VALUES (?, ?, ?, ?)",
        metric_rows,
    )


def build_db(db_path: Path) -> None:
    """Build the augmented SQLite database at the supplied path."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    build_schema(cur)
    insert_base_categories(cur)
    populate_metrics(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (bug-fixed edition)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database file will be written",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
