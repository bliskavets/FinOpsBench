import argparse
import sqlite3
from pathlib import Path

"""--------------------------------------------------------------------------
Augmented Synthetic Database Generator (FIXED)
---------------------------------------------
This generator produces a *richer* schema than the baseline version so that an
agent has to traverse additional indirections (multi-tool hops) to uncover the
numbers required to answer the benchmark question.

Schema Overview
---------------
1. fiscal_years
   • id (PK)       – surrogate key
   • year          – e.g. 2018, unique

2. grant_types
   • id (PK)       – surrogate key
   • code          – short code, e.g. "PSU", "RSU", "OPT"
   • description   – human-readable text

3. grant_fair_values
   • id (PK)
   • fiscal_year_id  – FK → fiscal_years.id
   • grant_type_id   – FK → grant_types.id
   • fair_value      – REAL (USD per share)

4. assumptions  (NOT REQUIRED FOR ANSWER, kept for realism)
   • id (PK)
   • fiscal_year_id             – FK → fiscal_years.id
   • expected_volatility        – REAL (pct)
   • risk_free_interest_rate    – REAL (pct)
   • expected_life              – REAL (years)

Additional noise rows are inserted (e.g., RSUs, Options) so that agents cannot
trust the first value they encounter.
--------------------------------------------------------------------------"""

# ---------------------------------------------------------------------------
# Ground-truth data required for the benchmark answer (grant type = "PSU")
# ---------------------------------------------------------------------------
CORE_DATA = {
    2016: {
        "expected_volatility": 15.90,
        "risk_free_interest_rate": 0.91,
        "expected_life": 3.0,
        "grant_date_fair_value_PSU": 77.16,
    },
    2017: {
        "expected_volatility": 17.40,
        "risk_free_interest_rate": 1.53,
        "expected_life": 3.0,
        "grant_date_fair_value_PSU": 72.81,
    },
    2018: {
        "expected_volatility": 17.23,
        "risk_free_interest_rate": 2.36,
        "expected_life": 3.0,
        "grant_date_fair_value_PSU": 73.62,
    },
}

# "Distractor" grant-date fair-value data for other award types
DISTRACTOR_GRANT_VALUES = {
    2016: {
        "RSU": 48.75,
        "OPT": 12.05,
    },
    2017: {
        "RSU": 49.10,
        "OPT": 13.40,
    },
    2018: {
        "RSU": 50.23,
        "OPT": 14.55,
    },
}

# ---------------------------------------------------------------------------
# SQL Schema DDL
# ---------------------------------------------------------------------------
SCHEMA_DDL = [
    """
    CREATE TABLE IF NOT EXISTS fiscal_years (
        id   INTEGER PRIMARY KEY AUTOINCREMENT,
        year INTEGER NOT NULL UNIQUE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS grant_types (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        code        TEXT NOT NULL UNIQUE,
        description TEXT
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS grant_fair_values (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        fiscal_year_id  INTEGER NOT NULL,
        grant_type_id   INTEGER NOT NULL,
        fair_value      REAL    NOT NULL,
        FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id),
        FOREIGN KEY (grant_type_id)  REFERENCES grant_types(id)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS assumptions (
        id                         INTEGER PRIMARY KEY AUTOINCREMENT,
        fiscal_year_id             INTEGER NOT NULL,
        expected_volatility        REAL NOT NULL,
        risk_free_interest_rate    REAL NOT NULL,
        expected_life              REAL NOT NULL,
        FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id)
    );
    """,
]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _insert_static_rows(cur: sqlite3.Cursor) -> None:
    """Populate *fiscal_years* and *grant_types* dimension tables."""
    # Fiscal years
    for yr in CORE_DATA.keys():
        cur.execute("INSERT OR IGNORE INTO fiscal_years (year) VALUES (?);", (yr,))

    # Grant types of interest (plus distractors)
    grant_codes = ["PSU", "RSU", "OPT"]
    for code in grant_codes:
        description = {
            "PSU": "Performance Stock Unit",
            "RSU": "Restricted Stock Unit",
            "OPT": "Employee Stock Option",
        }[code]
        cur.execute(
            "INSERT OR IGNORE INTO grant_types (code, description) VALUES (?, ?);",
            (code, description),
        )


def _get_id(cur: sqlite3.Cursor, table: str, where_col: str, value):
    """Return the surrogate id from *table* where *where_col* = *value*."""
    cur.execute(f"SELECT id FROM {table} WHERE {where_col} = ?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"No id found in {table} where {where_col}={value!r}")
    return int(row[0])


def _populate_metrics(cur: sqlite3.Cursor) -> None:
    """Insert assumptions and grant_fair_values, including distractor rows."""
    for yr, metrics in CORE_DATA.items():
        fy_id = _get_id(cur, "fiscal_years", "year", yr)

        # Store Monte-Carlo assumptions (for realism; not needed for answer)
        cur.execute(
            """
            INSERT INTO assumptions (
                fiscal_year_id, expected_volatility,
                risk_free_interest_rate, expected_life
            ) VALUES (?, ?, ?, ?);
            """,
            (
                fy_id,
                metrics["expected_volatility"],
                metrics["risk_free_interest_rate"],
                metrics["expected_life"],
            ),
        )

        # Insert true PSU fair value
        psu_type_id = _get_id(cur, "grant_types", "code", "PSU")
        cur.execute(
            """
            INSERT INTO grant_fair_values (fiscal_year_id, grant_type_id, fair_value)
            VALUES (?, ?, ?);
            """,
            (fy_id, psu_type_id, metrics["grant_date_fair_value_PSU"]),
        )

        # Insert distractor grant-type values
        for grant_code, val in DISTRACTOR_GRANT_VALUES[yr].items():
            type_id = _get_id(cur, "grant_types", "code", grant_code)
            cur.execute(
                """
                INSERT INTO grant_fair_values (fiscal_year_id, grant_type_id, fair_value)
                VALUES (?, ?, ?);
                """,
                (fy_id, type_id, val),
            )

# ---------------------------------------------------------------------------
# Public build function
# ---------------------------------------------------------------------------

def build_database(path: Path) -> None:
    """Create and fully populate the augmented SQLite database at *path*."""
    with sqlite3.connect(path) as conn:
        cur = conn.cursor()

        # Create schema objects
        for ddl in SCHEMA_DDL:
            cur.execute(ddl)

        # Dimension tables & fact tables
        _insert_static_rows(cur)
        _populate_metrics(cur)

        conn.commit()

# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def _parse_args():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    db_path = Path(args.output)

    # Always start fresh for reproducibility
    if db_path.exists():
        db_path.unlink()

    build_database(db_path)
    print(f"Augmented synthetic finance database written to {db_path.resolve()}")


if __name__ == "__main__":
    main()
