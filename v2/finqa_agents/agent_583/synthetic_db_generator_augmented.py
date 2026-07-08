import argparse
import os
import sqlite3
from datetime import datetime
from pathlib import Path

"""
synthetic_db_generator_augmented.py
------------------------------------------------
Builds a more elaborate SQLite database that still contains the key
information required to answer the question

    "disco losses improved by how much in 2001?"

Compared with the minimal database, the relevant numbers are now hidden
inside several relational tables amongst plenty of distracting data. An
agent must identify discontinued operations, pull their individual
pre-tax-loss figures for two fiscal years, aggregate the values and only
then can compute the final answer.

Schema (simplified)
-------------------
1) businesses
      id            INTEGER PRIMARY KEY
      name          TEXT UNIQUE
      status        TEXT      -- 'discontinued' | 'active'
      country       TEXT

2) financial_metrics
      id            INTEGER PRIMARY KEY
      business_id   INTEGER    REFERENCES businesses(id)
      year          INTEGER    -- e.g. 2001
      metric        TEXT       -- 'revenue' | 'pretax_loss' | others
      value_million REAL       -- value in *millions* of US dollars

The aggregate pre-tax-loss figures required by the task are preserved:

    •   1999 total discontinued loss  =  4   million
    •   2000 total discontinued loss  = 31   million
    •   2001 total discontinued loss  = 58   million

They are however split across four discontinued businesses, while extra
active businesses and irrelevant metrics/years are added as camouflage.
"""

# ---------------------------------------------------------------------------
# Data to be inserted (kept deterministic for reproducibility)
# ---------------------------------------------------------------------------

DISCONTINUED_BUSINESSES = [
    ("Power Direct", "USA"),
    ("GeoUtilities", "USA"),
    ("Termocandelaria", "Colombia"),
    ("IB Valley", "India"),
]

ACTIVE_BUSINESSES = [
    ("Solar Future", "Spain"),
    ("Wind Vision", "Denmark"),
    ("Hydro Max", "Canada"),
]

# Pretax-loss breakdown per business for each year (millions)
# Order corresponds to DISCONTINUED_BUSINESSES
PRETAX_LOSS_MATRIX = {
    1999: [1.5, 1.0, 1.0, 0.5],
    2000: [10.0, 9.0, 7.0, 5.0],
    2001: [25.0, 15.0, 12.0, 6.0],
}

# Some dummy revenue figures for both discontinued and active operations
REVENUE_MATRIX = {
    1999:  [20, 18, 16, 12,  40, 35, 30],
    2000:  [60, 55, 50, 45,  80, 78, 70],
    2001:  [90, 85, 80, 75, 120, 95, 88],
    2002:  [95, 90, 85, 80, 130, 98, 92],  # extra year – red herring
}

# ---------------------------------------------------------------------------
# Database construction helpers
# ---------------------------------------------------------------------------

def _create_schema(cursor: sqlite3.Cursor):
    cursor.execute(
        """
        CREATE TABLE businesses (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL,
            status   TEXT NOT NULL CHECK(status IN ('discontinued','active')),
            country  TEXT
        );
        """
    )

    cursor.execute(
        """
        CREATE TABLE financial_metrics (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            business_id   INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            metric        TEXT NOT NULL,
            value_million REAL NOT NULL,
            FOREIGN KEY(business_id) REFERENCES businesses(id)
        );
        """
    )


def _insert_businesses(cursor: sqlite3.Cursor):
    """Insert discontinued and active businesses."""
    for name, country in DISCONTINUED_BUSINESSES:
        cursor.execute(
            "INSERT INTO businesses (name, status, country) VALUES (?,?,?);",
            (name, "discontinued", country),
        )

    for name, country in ACTIVE_BUSINESSES:
        cursor.execute(
            "INSERT INTO businesses (name, status, country) VALUES (?,?,?);",
            (name, "active", country),
        )


def _fetch_business_id(cursor: sqlite3.Cursor, name: str) -> int:
    cursor.execute("SELECT id FROM businesses WHERE name = ?;", (name,))
    row = cursor.fetchone()
    if row is None:
        raise ValueError(f"Business '{name}' not found – DB integrity error.")
    return row[0]


def _insert_financial_metrics(cursor: sqlite3.Cursor):
    """Populate financial metrics for all businesses and years."""
    # Handle discontinued businesses first (pretax losses + revenue)
    for year, loss_list in PRETAX_LOSS_MATRIX.items():
        for idx, loss_value in enumerate(loss_list):
            biz_name, _country = DISCONTINUED_BUSINESSES[idx]
            biz_id = _fetch_business_id(cursor, biz_name)
            # Pretax loss (metric: 'pretax_loss')
            cursor.execute(
                """
                INSERT INTO financial_metrics (business_id, year, metric, value_million)
                VALUES (?,?,?,?);
                """,
                (biz_id, year, "pretax_loss", loss_value),
            )

    # Insert revenue rows for *all* businesses (discontinued + active) for more years
    all_businesses = DISCONTINUED_BUSINESSES + ACTIVE_BUSINESSES
    for year, revenue_values in REVENUE_MATRIX.items():
        if len(revenue_values) != len(all_businesses):
            raise ValueError(
                "Revenue matrix row length does not match number of businesses."
            )
        for idx, revenue in enumerate(revenue_values):
            biz_name, _country = all_businesses[idx]
            biz_id = _fetch_business_id(cursor, biz_name)
            cursor.execute(
                "INSERT INTO financial_metrics (business_id, year, metric, value_million) VALUES (?,?,?,?);",
                (biz_id, year, "revenue", float(revenue)),
            )


# ---------------------------------------------------------------------------
# Public function
# ---------------------------------------------------------------------------

def build_database(db_path: str):
    """Create (or overwrite) the SQLite file at *db_path* with the augmented schema."""
    # Ensure parent directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_businesses(cur)
    _insert_financial_metrics(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be written.",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(
        f"Augmented synthetic finance database successfully written to {args.output} "
        f"(UTC {datetime.utcnow().isoformat()})"
    )


if __name__ == "__main__":
    main()
