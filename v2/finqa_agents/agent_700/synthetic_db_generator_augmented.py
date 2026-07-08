import sqlite3
import argparse
import os
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* DB generator expands the minimal schema from the
previous step into a richer, multi-table layout that forces an
agent to execute a multi-hop reasoning chain to arrive at the
correct answer.

Key modelling decisions for the augmented schema
================================================
1.  Interest expense figures are stored **quarterly** (4 rows per
    year) instead of annually so that an agent must aggregate
    data.
2.  Amounts are stored in **thousands** of USD to introduce an
    additional unit-conversion hop (thousand → million).
3.  A lookup table ``expense_categories`` translates human-readable
    descriptions (e.g. "continuing operations") into compact
    category codes used in the fact table.
4.  Distractor data: The database also contains
    • quarterly interest expense for *discontinued operations* and
    • a handful of completely unrelated expense categories.  These
    extra rows increase the search space without affecting the
    correct computation path.

The resulting schema
--------------------
expense_categories(
    category_code TEXT PRIMARY KEY,
    description   TEXT UNIQUE NOT NULL
)

interest_expense_quarterly(
    year           INTEGER,
    quarter        INTEGER,        -- 1 .. 4
    category_code  TEXT,           -- FK → expense_categories
    amount_thousand REAL,          -- stored in *thousands* of USD
    PRIMARY KEY(year, quarter, category_code),
    FOREIGN KEY(category_code) REFERENCES expense_categories(category_code)
)

A separate lookup table for unit conversion is **not** introduced
because the conversion constant (1000) is trivial and will instead
be provided through a helper tool in ``tools_augmented.py``.
"""

# ---------------------------------------------------------------------------
# Helper functions to build and populate the database
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS expense_categories (
            category_code TEXT PRIMARY KEY,
            description   TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS interest_expense_quarterly (
            year            INTEGER NOT NULL,
            quarter         INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            category_code   TEXT    NOT NULL,
            amount_thousand REAL    NOT NULL,
            PRIMARY KEY (year, quarter, category_code),
            FOREIGN KEY (category_code) REFERENCES expense_categories(category_code)
        );
        """
    )

    conn.commit()


def insert_categories(conn: sqlite3.Connection) -> None:
    categories: List[Tuple[str, str]] = [
        ("CO", "continuing_operations"),
        ("DO", "discontinued_operations"),
        ("OE", "operating_expenses"),     # distractor
        ("GA", "general_and_administrative"),  # distractor
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO expense_categories (category_code, description) VALUES (?, ?);",
        categories,
    )
    conn.commit()


def _split_into_quarters(total_million: float, pattern: Tuple[float, float, float, float]) -> List[float]:
    """Utility: distribute *total_million* according to *pattern* percentages.

    The pattern must sum (approximately) to 1.0.  The function returns
    the four quarterly amounts **in thousands** of dollars.
    """
    assert len(pattern) == 4, "Pattern must have four elements (one per quarter)."
    if not abs(sum(pattern) - 1.0) <= 1e-6:
        raise ValueError("Quarterly distribution pattern must sum to 1.0")

    total_thousand = total_million * 1000  # convert
    return [round(total_thousand * p, 1) for p in pattern]


def populate_interest_expense(conn: sqlite3.Connection) -> None:
    """Insert quarterly interest expense for both continuing & discontinued ops.

    Continuing-operations figures are *vital* to answer the question.
    Discontinued-operations rows are pure distractors.
    """
    cur = conn.cursor()

    # Quarterly distribution pattern (approximate) – keeps the data
    # human-plausible while deterministic.
    pattern_2011 = (0.249, 0.247, 0.252, 0.252)  # sums to 1.0
    pattern_2012 = (0.249, 0.246, 0.251, 0.254)

    # -------------  Continuing operations (category_code = 'CO') -------------
    continuing_2011_q = _split_into_quarters(220.5, pattern_2011)
    continuing_2012_q = _split_into_quarters(245.2, pattern_2012)

    rows: List[Tuple[int, int, str, float]] = []
    for q, amt in enumerate(continuing_2011_q, start=1):
        rows.append((2011, q, "CO", amt))
    for q, amt in enumerate(continuing_2012_q, start=1):
        rows.append((2012, q, "CO", amt))

    # -------------  Discontinued operations (category_code = 'DO') ------------
    # Total discontinued interest expense (irrelevant for the question)
    discontinued_data = {
        2011: 47.4,  # million
        2012: 3.1,
    }
    pattern_do = (0.30, 0.15, 0.25, 0.30)  # arbitrary but plausible
    for yr, total_mn in discontinued_data.items():
        for q, amt in enumerate(_split_into_quarters(total_mn, pattern_do), start=1):
            rows.append((yr, q, "DO", amt))

    # -------------  Additional distractor categories -------------------------
    import random
    random.seed(42)  # deterministic noise
    for yr in (2011, 2012):
        for q in range(1, 5):
            # operating expenses (OE) – huge numbers
            rows.append((yr, q, "OE", round(random.uniform(50000, 80000), 1)))
            # G&A expenses (GA)
            rows.append((yr, q, "GA", round(random.uniform(10000, 20000), 1)))

    # -------------------------------------------------------------------------
    cur.executemany(
        """
        INSERT OR REPLACE INTO interest_expense_quarterly
            (year, quarter, category_code, amount_thousand)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite DB for the Duke Realty scenario."
    )
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="SQLite database file path (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure the target directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # (Re-)create DB
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        insert_categories(conn)
        populate_interest_expense(conn)
    finally:
        conn.close()

    print(f"[synthetic_db_generator_augmented] database created at: {args.output}")


if __name__ == "__main__":
    main()
