import argparse
import os
import sqlite3
from typing import List, Tuple


###############################################################################
# Synthetic Finance DB – Augmented Version                                    #
#                                                                             #
# The goal of this augmented generator is to build a significantly richer     #
# financial-reporting schema (multiple related tables, extra companies,       #
# additional line-items, irrelevant noise rows, etc.). While the original     #
# minimal DB stored the required figures in a single table, this version      #
# spreads the information across three tables and injects distractors so the  #
# retrieval path becomes multi-hop and less trivial for an agent.             #
###############################################################################

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _ensure_fresh_file(db_path: str):
    """Delete any pre-existing DB so we always start from a clean slate."""
    if os.path.exists(db_path):
        os.remove(db_path)


def _executescript(cur: sqlite3.Cursor, script: str):
    """Execute a multi-statement SQL script (convenience wrapper)."""
    cur.executescript(script)


# ---------------------------------------------------------------------------
# Data definitions (kept in Python lists so it is easy to expand/maintain)
# ---------------------------------------------------------------------------

COMPANIES: List[str] = [
    "UPS",  # United Parcel Service – our company of interest
    "FedEx",  # Distractor company
    "DHL",  # Another distractor company
]

YEARS: List[int] = [2010, 2011, 2012]

# Mapping of line-item names to the values for UPS (in millions)
UPS_CASH_FLOW_DATA: List[Tuple[int, float]] = [
    (2010, 3835.0),
    (2011, 7073.0),
    (2012, 7216.0),
]

# Distractor cash-flow values for the other carriers (completely arbitrary)
FEDEX_CASH_FLOW_DATA: List[Tuple[int, float]] = [
    (2010, 4600.0),
    (2011, 4920.0),
    (2012, 5115.0),
]

DHL_CASH_FLOW_DATA: List[Tuple[int, float]] = [
    (2010, 2200.0),
    (2011, 2380.0),
    (2012, 2495.0),
]

# Another set of irrelevant (noise) line-items we will load for every company
OTHER_LINE_ITEMS: List[str] = [
    "Net income",
    "Capital expenditures",
    "Free cash flow",
]

# For simplicity of generation, we’ll just assign arbitrary placeholder values
# for these other line-items.
PLACEHOLDER_VALUE_BY_YEAR = {
    2010: 1000.0,
    2011: 1100.0,
    2012: 1200.0,
}


# ---------------------------------------------------------------------------
# Main generator routine
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    """Create an augmented synthetic finance SQLite database."""

    _ensure_fresh_file(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # -------------------------------------------------------------------
    # Schema
    # -------------------------------------------------------------------
    schema_sql = """
    PRAGMA foreign_keys = ON;

    CREATE TABLE financial_statements (
        statement_id INTEGER PRIMARY KEY AUTOINCREMENT,
        company       TEXT NOT NULL,
        year          INTEGER NOT NULL,
        statement_type TEXT NOT NULL,         -- e.g., 'cash_flow', 'income_statement'
        UNIQUE(company, year, statement_type)
    );

    CREATE TABLE cash_flow_line_items (
        line_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE               -- e.g., 'Net cash from operating activities'
    );

    CREATE TABLE cash_flow_values (
        statement_id  INTEGER NOT NULL,
        line_item_id  INTEGER NOT NULL,
        value         REAL NOT NULL,           -- stored in millions
        unit          TEXT DEFAULT 'millions',
        PRIMARY KEY (statement_id, line_item_id),
        FOREIGN KEY (statement_id) REFERENCES financial_statements(statement_id) ON DELETE CASCADE,
        FOREIGN KEY (line_item_id)  REFERENCES cash_flow_line_items(line_item_id) ON DELETE CASCADE
    );

    -- Helpful indexes to speed lookups
    CREATE INDEX idx_statement_lookup ON financial_statements(company, year, statement_type);
    CREATE INDEX idx_cf_value_lookup ON cash_flow_values(line_item_id, statement_id);
    """
    _executescript(cur, schema_sql)

    # -------------------------------------------------------------------
    # Populate "Net cash from operating activities" line-item identifier
    # -------------------------------------------------------------------
    cur.execute(
        "INSERT INTO cash_flow_line_items(name) VALUES (?)",
        ("Net cash from operating activities",),
    )
    net_operating_id = cur.lastrowid

    # Also insert the unrelated line-items (noise)
    for item in OTHER_LINE_ITEMS:
        cur.execute("INSERT INTO cash_flow_line_items(name) VALUES (?)", (item,))

    # -------------------------------------------------------------------
    # Insert statements for every company / year (cash-flow only)
    # -------------------------------------------------------------------
    for company in COMPANIES:
        for yr in YEARS:
            cur.execute(
                "INSERT INTO financial_statements(company, year, statement_type) VALUES (?,?,?)",
                (company, yr, "cash_flow"),
            )

    # -------------------------------------------------------------------
    # Insert the relevant net-cash-from-operating values for UPS
    # -------------------------------------------------------------------
    # Helper to fetch statement_id quickly
    def _get_statement_id(comp: str, yr: int) -> int:
        cur.execute(
            "SELECT statement_id FROM financial_statements WHERE company = ? AND year = ? AND statement_type = 'cash_flow'",
            (comp, yr),
        )
        row = cur.fetchone()
        return row[0]

    for yr, val in UPS_CASH_FLOW_DATA:
        stmt_id = _get_statement_id("UPS", yr)
        cur.execute(
            "INSERT INTO cash_flow_values(statement_id, line_item_id, value) VALUES (?,?,?)",
            (stmt_id, net_operating_id, val),
        )

    # -------------------------------------------------------------------
    # Insert distractor values for FedEx & DHL (same line-item)
    # -------------------------------------------------------------------
    for company, data in (
        ("FedEx", FEDEX_CASH_FLOW_DATA),
        ("DHL", DHL_CASH_FLOW_DATA),
    ):
        for yr, val in data:
            stmt_id = _get_statement_id(company, yr)
            cur.execute(
                "INSERT INTO cash_flow_values(statement_id, line_item_id, value) VALUES (?,?,?)",
                (stmt_id, net_operating_id, val),
            )

    # -------------------------------------------------------------------
    # Populate the other (noise) line-items for every company / year
    # -------------------------------------------------------------------
    # Fetch all the non-operating line_item_ids
    cur.execute(
        "SELECT line_item_id, name FROM cash_flow_line_items WHERE name <> 'Net cash from operating activities'"
    )
    other_item_ids = [row[0] for row in cur.fetchall()]

    for company in COMPANIES:
        for yr in YEARS:
            stmt_id = _get_statement_id(company, yr)
            for li_id in other_item_ids:
                cur.execute(
                    "INSERT INTO cash_flow_values(statement_id, line_item_id, value) VALUES (?,?,?)",
                    (stmt_id, li_id, PLACEHOLDER_VALUE_BY_YEAR[yr]),
                )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help=f"Where to write the SQLite DB (default: {DB_DEFAULT_PATH})",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
