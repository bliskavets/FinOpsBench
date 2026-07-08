import argparse
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor):
    """Create a richer schema that normalises re-organisation data over
    several related tables.  The design purposefully splits information in a
    way that requires several joins to retrieve a single figure, making the
    environment more challenging for an agentic solution.
    """

    # Lookup table for every expense category that might appear in any type of
    # statement (not only re-organisation).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT UNIQUE NOT NULL
        );
        """
    )

    # High-level statement summary (e.g., re-organisation statement 2013).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS statements (
            statement_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            year          INTEGER NOT NULL,
            statement_type TEXT  NOT NULL,   -- e.g. 'reorganization', 'operating_expenses'
            total_amount_millions REAL       -- optional convenience / control total
        );
        """
    )

    # Bridge table that links individual categories to a given statement.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS statement_categories (
            stmt_cat_id INTEGER PRIMARY KEY AUTOINCREMENT,
            statement_id INTEGER NOT NULL,
            category_id  INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (statement_id) REFERENCES statements(statement_id),
            FOREIGN KEY (category_id)  REFERENCES categories(category_id)
        );
        """
    )

    # Additional tables holding unrelated or distracting data -----------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS operating_metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year      INTEGER NOT NULL,
            metric    TEXT    NOT NULL,
            value     REAL
        );
        """
    )


def _get_or_create_category(cur: sqlite3.Cursor, name: str) -> int:
    """Return the category_id for *name*, inserting the row if it doesn't exist."""
    row = cur.execute("SELECT category_id FROM categories WHERE name = ?", (name,)).fetchone()
    if row:
        return row[0]
    cur.execute("INSERT INTO categories (name) VALUES (?)", (name,))
    return cur.lastrowid


def _insert_statement(
    cur: sqlite3.Cursor,
    year: int,
    statement_type: str,
    total_amount: float | None,
    components: List[Tuple[str, float]],
):
    """Insert a statement row and the component category rows that belong to it.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2013)
    statement_type : str
        A label such as "reorganization" or "operating_expenses".
    total_amount : float | None
        Control total (can be NULL).  For the task-relevant 2013 re-org
        statement, we store the known 2640 value.
    components : list[(category_name, amount_millions)]
        Individual expense lines.
    """
    cur.execute(
        """
        INSERT INTO statements (year, statement_type, total_amount_millions)
        VALUES (?, ?, ?)
        """,
        (year, statement_type, total_amount),
    )
    stmt_id = cur.lastrowid

    for cat_name, amt in components:
        cat_id = _get_or_create_category(cur, cat_name)
        cur.execute(
            """
            INSERT INTO statement_categories (statement_id, category_id, amount_millions)
            VALUES (?, ?, ?)
            """,
            (stmt_id, cat_id, amt),
        )


def _populate_data(cur: sqlite3.Cursor):
    """Fill the augmented database with both relevant and distracting data."""

    # ----------------------------------------------------------
    # (1) TARGET – Re-organisation statement for 2013 (relevant)
    # ----------------------------------------------------------
    reorg_2013_components = [
        ("labor-related deemed claim", 1733),
        ("aircraft and facility financing renegotiations and rejections", 320),
        ("fair value of conversion discount", 218),
        ("professional fees", 199),  # << the critical figure
        ("other", 170),
    ]
    _insert_statement(
        cur,
        year=2013,
        statement_type="reorganization",
        total_amount=2640,  # control total stored in the parent statement row
        components=reorg_2013_components,
    )

    # ----------------------------------------------------------
    # (2) Additional years' re-org statements (distractors)
    # ----------------------------------------------------------
    _insert_statement(
        cur,
        year=2012,
        statement_type="reorganization",
        total_amount=2500,
        components=[
            ("labor-related deemed claim", 1600),
            ("professional fees", 180),
            ("other", 720),
        ],
    )

    _insert_statement(
        cur,
        year=2014,
        statement_type="reorganization",
        total_amount=2100,
        components=[
            ("labor-related deemed claim", 1400),
            ("professional fees", 150),
            ("other", 550),
        ],
    )

    # ----------------------------------------------------------
    # (3) Completely unrelated statement types for noise
    # ----------------------------------------------------------
    _insert_statement(
        cur,
        year=2013,
        statement_type="operating_expenses",
        total_amount=12345,
        components=[
            ("salaries", 5000),
            ("fuel", 3500),
            ("maintenance", 1800),
            ("marketing", 400),
            ("professional fees", 50),  # Confuser value; same category in diff context
        ],
    )

    # Insert a few random operating metrics that are never used but increase DB size
    cur.executemany(
        """
        INSERT INTO operating_metrics (year, metric, value)
        VALUES (?, ?, ?)
        """,
        [
            (2013, "available_seat_miles", 240000),
            (2013, "revenue_passenger_miles", 200000),
            (2014, "available_seat_miles", 250000),
            (2014, "revenue_passenger_miles", 210000),
        ],
    )


# ---------------------------------------------------------------------------
# Entrypoint – script execution
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Target SQLite file path for the generated DB.",
    )
    args = parser.parse_args()

    db_file = Path(args.output)
    db_file.parent.mkdir(parents=True, exist_ok=True)

    create_augmented_database(db_file)
