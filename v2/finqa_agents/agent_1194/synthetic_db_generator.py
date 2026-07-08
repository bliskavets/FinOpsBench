import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic database generator (baseline version)
# ---------------------------------------------------------------------------
# This script creates a very small SQLite database that contains exactly the
# facts required to answer the question: the grant-date fair-value per share
# for the years 2016, 2017 and 2018.  Additional, less-relevant numeric
# assumptions are also included so that the schema looks realistic, but they
# are *not* necessary for the final calculation.
# ---------------------------------------------------------------------------

DATA = {
    2016: {
        "expected_volatility": 15.90,
        "risk_free_interest_rate": 0.91,
        "expected_life": 3.0,
        "grant_date_fair_value": 77.16,
    },
    2017: {
        "expected_volatility": 17.40,
        "risk_free_interest_rate": 1.53,
        "expected_life": 3.0,
        "grant_date_fair_value": 72.81,
    },
    2018: {
        "expected_volatility": 17.23,
        "risk_free_interest_rate": 2.36,
        "expected_life": 3.0,
        "grant_date_fair_value": 73.62,
    },
}


SCHEMA_STATEMENTS = [
    # Table for the general Monte-Carlo assumptions (volatility, RFR, etc.)
    """
    CREATE TABLE IF NOT EXISTS assumptions (
        year INTEGER PRIMARY KEY,
        expected_volatility REAL NOT NULL,
        risk_free_interest_rate REAL NOT NULL,
        expected_life REAL NOT NULL
    );
    """,
    # Separate table for the grant-date fair values so that the agent has to
    # traverse at least one join (or two tool calls in later steps).
    """
    CREATE TABLE IF NOT EXISTS grant_fair_values (
        year INTEGER PRIMARY KEY,
        grant_date_fair_value REAL NOT NULL
    );
    """,
]


INSERT_ASSUMPTION_SQL = (
    "INSERT OR REPLACE INTO assumptions (year, expected_volatility, "
    "risk_free_interest_rate, expected_life) VALUES (?, ?, ?, ?);"
)
INSERT_FAIR_VALUE_SQL = (
    "INSERT OR REPLACE INTO grant_fair_values (year, grant_date_fair_value) "
    "VALUES (?, ?);"
)


def build_database(path: Path):
    """Create and populate the SQLite database at *path*."""
    with sqlite3.connect(path) as conn:
        cur = conn.cursor()
        # Create schema
        for stmt in SCHEMA_STATEMENTS:
            cur.execute(stmt)

        # Populate data from DATA mapping
        for yr, metrics in DATA.items():
            cur.execute(
                INSERT_ASSUMPTION_SQL,
                (
                    yr,
                    metrics["expected_volatility"],
                    metrics["risk_free_interest_rate"],
                    metrics["expected_life"],
                ),
            )
            cur.execute(
                INSERT_FAIR_VALUE_SQL,
                (
                    yr,
                    metrics["grant_date_fair_value"],
                ),
            )
        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # always generate fresh database

    build_database(db_path)

    print(f"Synthetic finance database created at: {db_path.resolve()}")
