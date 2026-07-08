import argparse
import sqlite3
import random
from typing import List, Tuple

# -------------------------------------------------------------
# Synthetic DB Generator (Augmented Version)
# -------------------------------------------------------------
# This generator builds a richer schema than the minimal version
# used in the earlier steps so that an agent has to navigate a
# more complex environment.  Irrelevant but realistic‐looking
# data are added for additional distraction.
# -------------------------------------------------------------

CATEGORY_NAMES: List[str] = [
    "Junior Subordinated Debt",   # <-- the category relevant to the answer
    "Senior Unsecured Debt",
    "Secured Debt",
    "Variable-Rate Debt",
    "Fixed-Rate Debt",
    "Commercial Paper",
]

YEARS: List[int] = list(range(2005, 2011))  # 2005-2010 inclusive

# Accurate figures for the target category (in millions of dollars)
TRUE_JUNIOR_SUBORDINATED_AMOUNTS = {
    2007: 23756,
    2008: 24060,
}

# For all other combinations we generate semi-random distractor amounts.
RANDOM_SEED = 42  # deterministic reproducibility
random.seed(RANDOM_SEED)

def create_schema(cur: sqlite3.Cursor):
    """Create all tables for the augmented schema."""

    cur.executescript(
        """
        DROP TABLE IF EXISTS debt_categories;
        DROP TABLE IF EXISTS financial_periods;
        DROP TABLE IF EXISTS debt_amounts;
        DROP TABLE IF EXISTS debt_notes;

        CREATE TABLE debt_categories (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE financial_periods (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE debt_amounts (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL,
            period_id    INTEGER NOT NULL,
            amount_million INTEGER NOT NULL,
            FOREIGN KEY (category_id)  REFERENCES debt_categories(id),
            FOREIGN KEY (period_id)    REFERENCES financial_periods(id)
        );

        -- Totally irrelevant meta information to increase noise
        CREATE TABLE debt_notes (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL,
            note_text    TEXT,
            FOREIGN KEY (category_id) REFERENCES debt_categories(id)
        );
        """
    )


def populate_static_tables(cur: sqlite3.Cursor):
    """Insert rows into debt_categories and financial_periods."""

    # Categories
    for name in CATEGORY_NAMES:
        cur.execute("INSERT INTO debt_categories (name) VALUES (?)", (name,))

    # Years / periods
    for yr in YEARS:
        cur.execute("INSERT INTO financial_periods (year) VALUES (?)", (yr,))


def get_category_id(cur: sqlite3.Cursor, category_name: str) -> int:
    cur.execute("SELECT id FROM debt_categories WHERE name = ?", (category_name,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Category '{category_name}' missing after insertion.")
    return row[0]


def get_period_id(cur: sqlite3.Cursor, year: int) -> int:
    cur.execute("SELECT id FROM financial_periods WHERE year = ?", (year,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Year '{year}' missing after insertion.")
    return row[0]


def populate_debt_amounts(cur: sqlite3.Cursor):
    """Fill debt_amounts with both true and distractor values."""

    # Pre-compute mapping dictionaries
    category_id_map = {
        name: get_category_id(cur, name) for name in CATEGORY_NAMES
    }
    period_id_map = {
        year: get_period_id(cur, year) for year in YEARS
    }

    # Insert data for every category-year pair
    for category_name in CATEGORY_NAMES:
        for year in YEARS:
            # Determine amount
            if (
                category_name == "Junior Subordinated Debt" and
                year in TRUE_JUNIOR_SUBORDINATED_AMOUNTS
            ):
                amount = TRUE_JUNIOR_SUBORDINATED_AMOUNTS[year]
            else:
                # Generate a realistic-looking but irrelevant amount
                amount = random.randint(1000, 80000)

            cur.execute(
                """
                INSERT INTO debt_amounts (category_id, period_id, amount_million)
                VALUES (?, ?, ?)
                """,
                (category_id_map[category_name], period_id_map[year], amount),
            )



def populate_debt_notes(cur: sqlite3.Cursor):
    """Insert irrelevant textual notes for added noise."""

    sample_notes: List[str] = [
        "Callable after 2025 subject to regulatory approval.",
        "Issued in multiple tranches across EMEA and APAC regions.",
        "Hedged via cross-currency swaps; see Note 9 to the consolidated statements.",
        "Backed by a diversified pool of collateral assets.",
        "Interest rate resets quarterly based on 3-month LIBOR.",
    ]

    # Attach random notes to every category
    cur.execute("SELECT id FROM debt_categories")
    cat_ids = [row[0] for row in cur.fetchall()]

    for cat_id in cat_ids:
        note_text = random.choice(sample_notes)
        cur.execute(
            "INSERT INTO debt_notes (category_id, note_text) VALUES (?, ?)",
            (cat_id, note_text),
        )


def create_database(db_path: str):
    """Main entry to build the augmented synthetic database."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_static_tables(cur)
    populate_debt_amounts(cur)
    populate_debt_notes(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database for the junior subordinated debt scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
