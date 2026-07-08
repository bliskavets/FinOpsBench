import argparse
import sqlite3
from pathlib import Path
import random

# ---------------------------------------------------------------------------
# Synthetic, *augmented* dataset.
# ---------------------------------------------------------------------------
# 1.  The data that are truly required to answer the question correspond to the
#     category "disposition and retirements" for fiscal-years 2004-2006.  They
#     are the same absolute values that were hard-coded in the non-augmented
#     version.
# 2.  To make the environment harder we create additional years, categories and
#     deduction lines that are *not* required.  An agent therefore has to
#     identify both the correct category and the correct years.
# 3.  We also split the information across three tables and introduce foreign
#     keys, so that at least two hops are needed to obtain the numbers.
# ---------------------------------------------------------------------------

CORE_DEDUCTIONS = {
    2004: 1390,
    2005: 15244,
    2006: 12807,
}

# Additional, irrelevant years & categories that serve as distractors.
EXTRA_YEARS = list(range(2001, 2004)) + [2007, 2008]
EXTRA_CATEGORIES = [
    "impairment losses",
    "goodwill write-offs",
    "asset re-valuations",
]

# Some pseudo-random but deterministic (seeded) values for the distractors so
# that the database is always generated identically.
RNG = random.Random(42)


# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    """Create a multi-table schema for the augmented environment."""
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year  INTEGER UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS deduction_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS deduction_entries (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id  INTEGER NOT NULL,
            category_id     INTEGER NOT NULL,
            amount          REAL    NOT NULL,
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id),
            FOREIGN KEY(category_id)    REFERENCES deduction_categories(id)
        )
        """
    )

    # A completely unrelated table just to add noise.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS additions_entries (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id  INTEGER NOT NULL,
            amount          REAL NOT NULL,
            FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id)
        )
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def _insert_fiscal_years(cur: sqlite3.Cursor):
    years = sorted(set(EXTRA_YEARS) | set(CORE_DEDUCTIONS.keys()))
    cur.executemany(
        "INSERT OR IGNORE INTO fiscal_years(year) VALUES (?)",
        [(y,) for y in years],
    )


def _insert_categories(cur: sqlite3.Cursor):
    categories = ["disposition and retirements"] + EXTRA_CATEGORIES
    cur.executemany(
        "INSERT OR IGNORE INTO deduction_categories(name) VALUES (?)",
        [(c,) for c in categories],
    )


def _get_id(cur: sqlite3.Cursor, table: str, column: str, value):
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"{value!r} not found in {table}.{column}")
    return row[0]


def _insert_core_deductions(cur: sqlite3.Cursor):
    cat_id = _get_id(cur, "deduction_categories", "name", "disposition and retirements")
    for year, amount in CORE_DEDUCTIONS.items():
        fy_id = _get_id(cur, "fiscal_years", "year", year)
        cur.execute(
            """
            INSERT INTO deduction_entries(fiscal_year_id, category_id, amount)
            VALUES (?, ?, ?)
            """,
            (fy_id, cat_id, float(amount)),
        )


def _insert_extra_deductions(cur: sqlite3.Cursor):
    # For every extra year we write a random deduction for every *extra* category
    for year in EXTRA_YEARS + list(CORE_DEDUCTIONS.keys()):
        fy_id = _get_id(cur, "fiscal_years", "year", year)
        for cat in EXTRA_CATEGORIES:
            cat_id = _get_id(cur, "deduction_categories", "name", cat)
            random_amount = round(RNG.uniform(1_000, 50_000), 2)
            cur.execute(
                """
                INSERT INTO deduction_entries(fiscal_year_id, category_id, amount)
                VALUES (?, ?, ?)
                """,
                (fy_id, cat_id, random_amount),
            )


def _insert_additions(cur: sqlite3.Cursor):
    for year in EXTRA_YEARS + list(CORE_DEDUCTIONS.keys()):
        fy_id = _get_id(cur, "fiscal_years", "year", year)
        random_addition = round(RNG.uniform(70_000, 100_000), 2)
        cur.execute(
            "INSERT INTO additions_entries(fiscal_year_id, amount) VALUES (?, ?)",
            (fy_id, random_addition),
        )


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    _insert_fiscal_years(cur)
    _insert_categories(cur)
    _insert_core_deductions(cur)
    _insert_extra_deductions(cur)
    _insert_additions(cur)
    conn.commit()


# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an *augmented* synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target path for the SQLite database.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()  # Re-create from scratch for determinism

    build_database(db_path)


if __name__ == "__main__":
    main()
