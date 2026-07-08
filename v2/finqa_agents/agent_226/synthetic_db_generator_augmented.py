import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Synthetic data to populate the *augmented* finance database.
# This contains the same factual information that is necessary to answer the
# question (minimum obligations), but surrounds it with extra structure and
# distractor data to make the environment harder for an agent.
# ---------------------------------------------------------------------------

# Period definitions (label, start_date, end_date).  Dates are ISO strings.
# The ``order_idx`` (chronological order) will be the position in this list + 1.
PERIODS: List[Tuple[str, str, Optional[str]]] = [
    ("2017", "2017-01-01", "2017-12-31"),
    ("2018", "2018-01-01", "2018-12-31"),
    ("2019", "2019-01-01", "2019-12-31"),
    ("2020", "2020-01-01", "2020-12-31"),
    ("2021", "2021-01-01", "2021-12-31"),
    # "2022 and thereafter" is treated as an open-ended period.
    ("2022 and thereafter", "2022-01-01", None),
]

# Core factual amounts for *minimum* sponsorship & other marketing obligations
MINIMUM_OBLIGATION_AMOUNTS = [176_138, 166_961, 142_987, 124_856, 118_168, 626_495]

# For extra difficulty we add *irrelevant* obligation types with plausible-looking data.
EXTRA_OBLIGATION_TYPES = {
    "performance_incentive": lambda: random.randint(5_000, 25_000),
    "product_supply": lambda: random.randint(10_000, 60_000),
}

# The obligation type that actually matters for the task.
MINIMUM_TYPE = "minimum"

# ---------------------------------------------------------------------------
# Database creation helpers
# ---------------------------------------------------------------------------

def create_tables(cur: sqlite3.Cursor):
    """Create all tables for the augmented schema."""
    cur.executescript(
        """
        DROP TABLE IF EXISTS fiscal_periods;
        DROP TABLE IF EXISTS obligation_types;
        DROP TABLE IF EXISTS obligations;
        DROP TABLE IF EXISTS obligation_totals;

        CREATE TABLE fiscal_periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            label       TEXT NOT NULL UNIQUE,
            start_date  TEXT NOT NULL,
            end_date    TEXT,               -- NULL means open-ended
            order_idx   INTEGER NOT NULL    -- chronological ranking (1 = earliest)
        );

        CREATE TABLE obligation_types (
            type TEXT PRIMARY KEY
        );

        CREATE TABLE obligations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id   INTEGER NOT NULL,
            type        TEXT NOT NULL,
            amount      INTEGER NOT NULL,   -- stored in thousands of USD
            FOREIGN KEY (period_id) REFERENCES fiscal_periods(id),
            FOREIGN KEY (type)      REFERENCES obligation_types(type)
        );

        -- Convenience table storing pre-computed totals for each obligation type.
        CREATE TABLE obligation_totals (
            type          TEXT PRIMARY KEY,
            total_amount  INTEGER NOT NULL,
            FOREIGN KEY (type) REFERENCES obligation_types(type)
        );
        """
    )


def populate_reference_data(cur: sqlite3.Cursor):
    """Insert periods, obligation types, obligations and totals."""

    # 1. fiscal_periods ------------------------------------------------------
    period_id_lookup = {}
    for idx, (label, start, end) in enumerate(PERIODS, start=1):
        cur.execute(
            """
            INSERT INTO fiscal_periods (label, start_date, end_date, order_idx)
            VALUES (?, ?, ?, ?)
            """,
            (label, start, end, idx),
        )
        period_id_lookup[label] = cur.lastrowid

    # 2. obligation_types ----------------------------------------------------
    all_types = [MINIMUM_TYPE] + list(EXTRA_OBLIGATION_TYPES.keys())
    cur.executemany(
        "INSERT INTO obligation_types (type) VALUES (?)",
        [(t,) for t in all_types],
    )

    # 3. obligations ---------------------------------------------------------
    # Insert factual *minimum* obligations first.
    for (label, _, _), amount in zip(PERIODS, MINIMUM_OBLIGATION_AMOUNTS):
        cur.execute(
            """
            INSERT INTO obligations (period_id, type, amount)
            VALUES (?, ?, ?)
            """,
            (period_id_lookup[label], MINIMUM_TYPE, amount),
        )

    # Insert irrelevant extra obligations to distract the agent.
    for extra_type, generator in EXTRA_OBLIGATION_TYPES.items():
        for label, _, _ in PERIODS:
            cur.execute(
                "INSERT INTO obligations (period_id, type, amount) VALUES (?, ?, ?)",
                (period_id_lookup[label], extra_type, generator()),
            )

    # 4. obligation_totals ---------------------------------------------------
    # Only *minimum* total is truly needed for the question, but we also store
    # totals for the other types to keep the schema symmetric.
    total_minimum = sum(MINIMUM_OBLIGATION_AMOUNTS)
    cur.execute(
        "INSERT INTO obligation_totals (type, total_amount) VALUES (?, ?)",
        (MINIMUM_TYPE, total_minimum),
    )

    for extra_type in EXTRA_OBLIGATION_TYPES.keys():
        cur.execute(
            """
            INSERT INTO obligation_totals (type, total_amount)
            VALUES (?, (
                SELECT SUM(amount) FROM obligations WHERE type = ?
            ))
            """,
            (extra_type, extra_type),
        )


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def create_database(db_path: Path):
    """Generate the augmented SQLite database at the provided path."""
    with sqlite3.connect(str(db_path)) as conn:
        cur = conn.cursor()
        create_tables(cur)
        populate_reference_data(cur)
        conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with a more complex schema.",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create (will be overwritten).",
    )
    args = parser.parse_args()

    output_path = Path(args.output).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    create_database(output_path)


if __name__ == "__main__":
    main()
