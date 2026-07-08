import argparse
import random
import sqlite3
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* database generator intentionally builds a more
complicated schema than the minimal version.  The core information
required to answer the question (interest-income figures for 2016 &
2017) is now hidden inside a multi-table structure that also contains
lots of distracting – yet realistic looking – finance data so that an
agent must follow a longer reasoning path.

Schema overview (only the tables relevant for the answer are listed):

    financial_statements
        id          INTEGER  PRIMARY KEY AUTOINCREMENT
        year        INTEGER  UNIQUE NOT NULL  -- fiscal year
        filing_date TEXT              -- ISO date string

    financial_line_items
        id              INTEGER  PRIMARY KEY AUTOINCREMENT
        statement_id    INTEGER  NOT NULL  -- FK → financial_statements(id)
        line_item       TEXT     NOT NULL  -- e.g. "interest_income",
                                            --      "revenue", "net_income", …
        amount          REAL     NOT NULL  -- value in millions

Apart from the two years that matter to the task (2016 & 2017) we also
seed several *decoy* years plus plenty of additional line-items so that
simple pattern matching on the database content becomes infeasible.
"""

# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_statements (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            year         INTEGER UNIQUE NOT NULL,
            filing_date  TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_line_items (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id  INTEGER NOT NULL,
            line_item     TEXT    NOT NULL,
            amount        REAL    NOT NULL,
            FOREIGN KEY(statement_id) REFERENCES financial_statements(id)
        );
        """
    )
    conn.commit()


def _insert_statement(conn: sqlite3.Connection, year: int, filing_date: str) -> int:
    """Insert a row into *financial_statements* and return the row id."""
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO financial_statements (year, filing_date) VALUES (?, ?);",
        (year, filing_date),
    )
    conn.commit()
    cur.execute("SELECT id FROM financial_statements WHERE year = ?;", (year,))
    return cur.fetchone()[0]


def _insert_line_item(conn: sqlite3.Connection, statement_id: int, line_item: str, amount: float):
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO financial_line_items (statement_id, line_item, amount)
        VALUES (?, ?, ?);
        """,
        (statement_id, line_item.lower(), amount),
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Core data population
# ---------------------------------------------------------------------------

# Definitive interest-income figures (amounts in millions) – the *ground truth* we
# need for the question at hand.
_CORE_INTEREST_INCOME = {
    2016: 20.1,
    2017: 19.4,
}

# A set of decoy years to make the DB look more realistic.
_DECOY_YEARS = list(range(2010, 2016)) + [2018, 2019, 2020]

# Some random line-item names that have nothing to do with the answer.
_OTHER_LINE_ITEMS = [
    "revenue",
    "cost_of_goods_sold",
    "operating_expenses",
    "research_and_development",
    "net_income",
    "tax_expense",
    "interest_expense",
]


def _random_amount() -> float:
    """Return a pseudo-realistic random amount in millions (rounded to 1 d.p.)."""
    return round(random.uniform(50, 5_000), 1)


def _populate_year(conn: sqlite3.Connection, year: int, interest_income: float | None = None):
    """Populate *one* fiscal year with lots of line-items.

    If *interest_income* is provided, it will be used; otherwise a random value
    will be generated.
    """
    # Random filing date between 60 and 120 days after year end.
    filing_date = (datetime(year + 1, 3, 1) + timedelta(days=random.randint(-30, 30))).date().isoformat()
    stmt_id = _insert_statement(conn, year, filing_date)

    # Insert the required interest-income (ground-truth or random).
    actual_interest_income = interest_income if interest_income is not None else _random_amount()
    _insert_line_item(conn, stmt_id, "interest_income", actual_interest_income)

    # Insert a bunch of other noisy line-items.
    for item in _OTHER_LINE_ITEMS:
        _insert_line_item(conn, stmt_id, item, _random_amount())


def populate_database(conn: sqlite3.Connection):
    """Fill the database with *both* the essential and noisy data."""
    # First, decoy years (noisy data only)
    for year in _DECOY_YEARS:
        _populate_year(conn, year)  # no explicit interest-income given → random

    # Now the two years we care about with *exact* interest-income values.
    for yr, val in _CORE_INTEREST_INCOME.items():
        _populate_year(conn, yr, interest_income=val)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        _create_schema(conn)
        populate_database(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Use deterministic randomness so that test runs are reproducible.
    random.seed(42)
    main(args.output)
