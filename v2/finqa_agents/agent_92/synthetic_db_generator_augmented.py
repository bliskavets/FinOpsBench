import argparse
import sqlite3
from pathlib import Path
import random

""" 
This script generates a more elaborate synthetic SQLite finance database that
still contains the information required to answer the EPS / shares–outstanding
question, but also holds plenty of irrelevant (distractor) data so that an
agent must follow the correct multi-hop reasoning chain to arrive at the
solution.

Schema (main entities)
──────────────────────
1. income_statements
   id            INTEGER  primary key autoincrement
   year          INTEGER  fiscal year (2003 … 2007)
   line_item     TEXT     e.g. "Net Income", "Total Revenue"
   statement_typ TEXT     "reported" | "pro_forma"
   amount_mil    REAL     dollar amount in millions

2. earnings_per_share
   id            INTEGER primary key autoincrement
   year          INTEGER fiscal year
   eps_type      TEXT    "basic" | "diluted"
   presentation  TEXT    "reported" | "pro_forma"
   eps_value     REAL    dollars per share

3. metadata (irrelevant for the task – pure distraction)
   key TEXT primary key, value TEXT

Only one single combination of values is actually needed to compute the final
answer:
    year = 2005,
    line_item = "Net Income", statement_typ = "reported"  → 838.0 (mil)
    eps_type = "basic", presentation = "reported"         → 2.53 (USD)
All other inserted rows are noise.
"""

_RANDOM_SEED = 14
random.seed(_RANDOM_SEED)

# ----------------------------------------------------------------------------
# Helper functions to keep the code tidy
# ----------------------------------------------------------------------------

def _create_tables(conn: sqlite3.Connection):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS income_statements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            line_item TEXT NOT NULL,
            statement_typ TEXT NOT NULL,
            amount_mil REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS earnings_per_share (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            eps_type TEXT NOT NULL,
            presentation TEXT NOT NULL,
            eps_value REAL NOT NULL
        );

        -- Table that has absolutely nothing to do with the task – pure noise
        CREATE TABLE IF NOT EXISTS metadata (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        """
    )


def _insert_noise_income_rows(conn: sqlite3.Connection):
    """Insert lots of irrelevant rows for several years and line items."""
    years = [2003, 2004, 2005, 2006, 2007]
    items = [
        "Total Revenue",
        "Operating Income",
        "Gross Profit",
        "EBITDA",
        "Research & Development",
    ]
    for year in years:
        for stmt_typ in ["reported", "pro_forma"]:
            for item in items:
                amount = round(random.uniform(500, 5000), 1)
                conn.execute(
                    """
                    INSERT INTO income_statements (year, line_item, statement_typ, amount_mil)
                    VALUES (?, ?, ?, ?)
                    """,
                    (year, item, stmt_typ, amount),
                )


def _insert_core_income_row(conn: sqlite3.Connection):
    """Row that is actually relevant for the correct answer."""
    conn.execute(
        """
        INSERT INTO income_statements (year, line_item, statement_typ, amount_mil)
        VALUES (2005, 'Net Income', 'reported', 838.0)
        """
    )

    # Additional misleading rows for Net Income
    for stmt_typ, amt in [("pro_forma", 831.0), ("reported", 912.0)]:  # the 912 for 2006 is a trap
        conn.execute(
            """
            INSERT INTO income_statements (year, line_item, statement_typ, amount_mil)
            VALUES (?, 'Net Income', ?, ?)
            """,
            (2006 if amt == 912.0 else 2005, stmt_typ, amt),
        )


def _insert_eps_rows(conn: sqlite3.Connection):
    years = [2003, 2004, 2005, 2006, 2007]
    for year in years:
        for presentation in ["reported", "pro_forma"]:
            # baseline random numbers
            b_eps = round(random.uniform(1.5, 4.0), 2)
            d_eps = round(b_eps - random.uniform(0.01, 0.15), 2)
            conn.executemany(
                """
                INSERT INTO earnings_per_share (year, eps_type, presentation, eps_value)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (year, "basic", presentation, b_eps),
                    (year, "diluted", presentation, d_eps),
                ],
            )

    # Overwrite with the real values we actually need
    conn.execute(
        """
        UPDATE earnings_per_share
        SET eps_value = 2.53
        WHERE year = 2005 AND eps_type = 'basic' AND presentation = 'reported'
        """
    )


def _insert_metadata_noise(conn: sqlite3.Connection):
    conn.executemany(
        "INSERT INTO metadata (key, value) VALUES (?, ?)",
        [
            ("company_name", "ACME Corp."),
            ("industry", "Diversified Financials"),
            ("founded", "1888"),
        ],
    )


def _generate(db_path: Path):
    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = OFF;")

        _create_tables(conn)
        _insert_noise_income_rows(conn)
        _insert_core_income_row(conn)
        _insert_eps_rows(conn)
        _insert_metadata_noise(conn)

        conn.commit()


# ----------------------------------------------------------------------------
# CLI entry-point
# ----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with distractor data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    _generate(Path(args.output))


if __name__ == "__main__":
    main()
