import argparse
import os
import sqlite3
from typing import Dict, Any

# ----------------------------------------------------------------------------
# Synthetic *augmented* database generator                                      
# ----------------------------------------------------------------------------
# The goal of this augmented generator is to create a *richer* schema than the
# minimal one used in the basic environment so that retrieving the answer now
# requires at least one JOIN plus a filter on the right "period" record.  The
# key information is the *total* amount for each obligation category, which is
# stored as a row in a separate `periods` dimension table (label == "total").
# Additional categories and periods are deliberately inserted as distractors.
# ----------------------------------------------------------------------------

DB_DEFAULT_NAME = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Domain data (in millions) – a faithful transcription of the scenario table   
# -----------------------------------------------------------------------------

CATEGORY_TOTALS: Dict[str, Dict[str, Any]] = {
    "long-term debt": {
        "total": 104.3,
        "2008": None,
        "2009-2010": None,
        "2011-2012": 104.3,
        "2013+": None,
    },
    "operating leases": {
        "total": 134.3,
        "2008": 35.4,
        "2009-2010": 50.0,
        "2011-2012": 28.6,
        "2013+": 20.3,
    },
    "purchase obligations": {
        "total": 24.6,
        "2008": 23.2,
        "2009-2010": 1.4,
        "2011-2012": None,
        "2013+": None,
    },
    "long-term income taxes payable": {
        "total": 137.0,
        "2008": None,
        "2009-2010": 57.7,
        "2011-2012": 53.9,
        "2013+": 25.4,
    },
    "other long-term liabilities": {
        "total": 191.4,
        "2008": None,
        "2009-2010": 47.3,
        "2011-2012": 17.1,
        "2013+": 127.0,
    },
    "total contractual obligations": {
        "total": 591.6,
        "2008": 58.6,
        "2009-2010": 156.4,
        "2011-2012": 203.9,
        "2013+": 172.7,
    },
    # ------------------------------------------------------------------
    # Decoy / distractor categories (only present in the augmented DB)
    # ------------------------------------------------------------------
    "maintenance contracts": {
        "total": 42.0,
        "2008": 5.0,
        "2009-2010": 7.0,
        "2011-2012": 10.0,
        "2013+": 20.0,
    },
    "contingent liabilities": {
        "total": 50.0,
        "2008": None,
        "2009-2010": None,
        "2011-2012": 12.0,
        "2013+": 38.0,
    },
}

# Canonical list of period labels – the label text is what the tools will use.
PERIODS = [
    ("total", None, None),  # totals do not belong to a specific start/end year
    ("2008", 2008, 2008),
    ("2009-2010", 2009, 2010),
    ("2011-2012", 2011, 2012),
    ("2013+", 2013, None),  # open-ended “thereafter” period
]


# -----------------------------------------------------------------------------
# Helper routines                                                               
# -----------------------------------------------------------------------------

def _safe_remove(path: str):
    if os.path.exists(path):
        os.remove(path)


def _create_schema(cur: sqlite3.Cursor):
    # Dimension tables
    cur.execute(
        """
        CREATE TABLE obligation_categories (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE periods (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            label       TEXT NOT NULL UNIQUE,   -- e.g. "2009-2010", "total"
            start_year  INTEGER,               -- NULL for aggregate rows
            end_year    INTEGER                -- NULL means open-ended
        );
        """
    )

    # Fact table (many-to-many between categories and periods)
    cur.execute(
        """
        CREATE TABLE category_period_amounts (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL,
            period_id    INTEGER NOT NULL,
            amount       REAL,                 -- NULL means not applicable / not disclosed
            FOREIGN KEY(category_id) REFERENCES obligation_categories(id),
            FOREIGN KEY(period_id) REFERENCES periods(id)
        );
        """
    )


def _populate_dimensions(cur: sqlite3.Cursor):
    # Insert categories
    for cat in CATEGORY_TOTALS.keys():
        cur.execute(
            "INSERT INTO obligation_categories (name) VALUES (?);",
            (cat,),
        )

    # Insert periods
    for label, start, end in PERIODS:
        cur.execute(
            "INSERT INTO periods (label, start_year, end_year) VALUES (?, ?, ?);",
            (label, start, end),
        )


def _populate_facts(cur: sqlite3.Cursor):
    # Pre-fetch dimension IDs for fast inserts
    cur.execute("SELECT id, name FROM obligation_categories;")
    cat_id_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, label FROM periods;")
    period_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # Insert one row per (category, period) combination that appears in the data
    for cat_name, period_dict in CATEGORY_TOTALS.items():
        category_id = cat_id_map[cat_name]
        for period_label, amount in period_dict.items():
            period_id = period_id_map[period_label]
            cur.execute(
                "INSERT INTO category_period_amounts (category_id, period_id, amount) VALUES (?, ?, ?);",
                (category_id, period_id, amount),
            )


# -----------------------------------------------------------------------------
# Main entry point                                                              
# -----------------------------------------------------------------------------

def build_augmented_db(db_path: str):
    _safe_remove(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_dimensions(cur)
    _populate_facts(cur)

    conn.commit()
    conn.close()
    print(f"Augmented synthetic DB generated at: {db_path}")


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_NAME,
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_db(args.output)


if __name__ == "__main__":
    main()
