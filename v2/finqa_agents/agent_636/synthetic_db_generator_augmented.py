import argparse
import sqlite3
import random
from typing import List, Tuple

# -----------------------------------------------------------------------------
#  Data section – core contractual-obligations figures (in millions of USD)
# -----------------------------------------------------------------------------

# Label order that will be stored in the "amounts_by_period" table
PERIODS: List[str] = [
    "total",      # grand total for the obligation
    "lt_1y",      # < 1 year
    "btw_1_3y",   # 1-3 years
    "btw_3_5y",   # 3-5 years
    "gt_5y",      # > 5 years
]

# Canonical data extracted from the Intel 2017 contractual-obligations footnote
# Each entry is (obligation_name, [total, <1y, 1-3y, 3-5y, >5y], category)
CORE_DATA: List[Tuple[str, List[float], str]] = [
    (
        "operating lease obligations",
        [1245, 215, 348, 241, 441],
        "lease",
    ),
    (
        "capital purchase obligations",
        [12068, 9689, 2266, 113, 2014],
        "purchase",
    ),
    (
        "other purchase obligations and commitments",
        [2692, 1577, 1040, 55, 20],
        "purchase",
    ),
    (
        "tax obligations",
        [6120, 490, 979, 979, 3672],
        "tax",
    ),
    (
        "long-term debt obligations",
        [42278, 1495, 5377, 8489, 26917],
        "debt",
    ),
    (
        "other long-term liabilities",
        [1544, 799, 422, 190, 133],
        "liability",
    ),
    (
        "total",  # synthetic roll-up row
        [65947, 14265, 10432, 10067, 31183],
        "aggregate",
    ),
]

# Noise rows that are *not* required for the correct solution but make the DB
# larger and therefore the search space harder.
NOISE_OBLIGATIONS: List[str] = [
    "interest rate swap obligations",
    "cross-currency swap agreements",
    "vendor financing commitments",
    "contingent milestone payments",
    "environmental remediation reserves",
]

def _generate_noise_amounts() -> List[float]:
    """Create a 5-element vector of random numbers that *do not* interfere with
    the official totals – these rows are excluded from the roll-up calculation
    in the tools, so the exact figures do not matter as long as they look
    plausible.
    """
    grand_total = random.randint(200, 3_000)
    # Randomly split the total into four buckets (<1y, 1-3y, 3-5y, >5y)
    weights = [random.uniform(0.1, 0.4) for _ in range(4)]
    s = sum(weights)
    weights = [w / s for w in weights]
    by_period = [0]  # placeholder for the grand total – patched later
    by_period.extend([round(grand_total * w) for w in weights])
    # Adjust the last period so that the subtotals add up exactly
    missing = grand_total - sum(by_period[1:])
    by_period[-1] += missing
    by_period[0] = grand_total
    return by_period

# -----------------------------------------------------------------------------
#  Schema helpers
# -----------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor):
    """(Re)create the database schema.

    We *drop* the objects first to avoid mismatches with an older, simpler
    schema that may already exist on disk (e.g. created by the non-augmented
    generator).  This makes the script idempotent and eliminates the
    OperationalError that arises when inserting a `category_id` column into an
    existing table that does not have one.
    """
    cur.executescript(
        """
        DROP VIEW  IF EXISTS obligation_totals;
        DROP TABLE IF EXISTS amounts_by_period;
        DROP TABLE IF EXISTS obligations;
        DROP TABLE IF EXISTS categories;
        """
    )

    cur.executescript(
        """
        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        );

        CREATE TABLE obligations (
            obligation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            category_id INTEGER,
            FOREIGN KEY (category_id) REFERENCES categories(category_id)
        );

        CREATE TABLE amounts_by_period (
            amount_id INTEGER PRIMARY KEY AUTOINCREMENT,
            obligation_id INTEGER,
            period_label TEXT,
            amount REAL,
            FOREIGN KEY (obligation_id) REFERENCES obligations(obligation_id)
        );

        -- Convenience view (one row per obligation, "total" only)
        CREATE VIEW obligation_totals AS
            SELECT o.obligation_id AS id,
                   o.name           AS name,
                   a.amount         AS total
            FROM obligations o
            JOIN amounts_by_period a
              ON o.obligation_id = a.obligation_id
             AND a.period_label   = 'total';
        """
    )

# -----------------------------------------------------------------------------
#  Data-population helpers
# -----------------------------------------------------------------------------

def _get_category_id(cur: sqlite3.Cursor, category: str) -> int:
    cur.execute("INSERT OR IGNORE INTO categories(name) VALUES (?)", (category,))
    cur.execute("SELECT category_id FROM categories WHERE name = ?", (category,))
    return cur.fetchone()[0]

def _insert_obligation(cur: sqlite3.Cursor, name: str, category: str) -> int:
    cat_id = _get_category_id(cur, category)
    cur.execute(
        "INSERT OR IGNORE INTO obligations(name, category_id) VALUES (?, ?)",
        (name, cat_id),
    )
    cur.execute("SELECT obligation_id FROM obligations WHERE name = ?", (name,))
    return cur.fetchone()[0]


def _insert_obligation_with_amounts(cur: sqlite3.Cursor, name: str, amounts: List[float], category: str) -> None:
    obligation_id = _insert_obligation(cur, name, category)

    # Before inserting, purge any pre-existing amounts for this obligation to
    # keep the table clean when the script is run multiple times.
    cur.execute("DELETE FROM amounts_by_period WHERE obligation_id = ?", (obligation_id,))

    for period_label, amount in zip(PERIODS, amounts):
        cur.execute(
            """
            INSERT INTO amounts_by_period (obligation_id, period_label, amount)
            VALUES (?, ?, ?)
            """,
            (obligation_id, period_label, amount),
        )


def populate_core_data(cur: sqlite3.Cursor) -> None:
    for name, amounts, category in CORE_DATA:
        _insert_obligation_with_amounts(cur, name, amounts, category)


def populate_noise_data(cur: sqlite3.Cursor, rng_seed: int = 42) -> None:
    random.seed(rng_seed)
    for noise_name in NOISE_OBLIGATIONS:
        amounts = _generate_noise_amounts()
        category = random.choice(["derivative", "commitment", "reserve"])
        _insert_obligation_with_amounts(cur, noise_name, amounts, category)

# -----------------------------------------------------------------------------
#  Main entry point
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",  # keep the same default so that the rest of the pipeline works
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    create_schema(cur)
    populate_core_data(cur)
    populate_noise_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
