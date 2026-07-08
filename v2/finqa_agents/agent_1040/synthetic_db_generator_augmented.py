import argparse
import os
import sqlite3
import random
from typing import Dict, Tuple

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# This *augmented* version of the database generator expands the simple finance
# data model into a richer, multi-table schema containing quarterly records,
# additional fund categories, extra calendar years, and a few "distractor"
# tables that are NOT required to solve the task.  The objective is to increase
# the search space (and the number of potential wrong turns) for an agentic
# model, while keeping the core information path intact.
# -----------------------------------------------------------------------------
# SCHEMA OVERVIEW
#   fund_categories(
#       id              INTEGER PRIMARY KEY,
#       name            TEXT UNIQUE NOT NULL
#   )
#
#   fund_quarterly_reports(
#       id              INTEGER PRIMARY KEY,
#       category_id     INTEGER NOT NULL,
#       fiscal_year     INTEGER NOT NULL,
#       quarter         INTEGER NOT NULL,   -- 1..4
#       fair_value_mn   REAL    NOT NULL,
#       unfunded_mn     REAL    NOT NULL,
#       FOREIGN KEY(category_id) REFERENCES fund_categories(id)
#   )
#
#   macro_economic_indicators(                    -- distractor table
#       id              INTEGER PRIMARY KEY,
#       calendar_year   INTEGER,
#       indicator_name  TEXT,
#       indicator_value REAL
#   )
#
#   exchange_rates(                              -- distractor table
#       id              INTEGER PRIMARY KEY,
#       calendar_year   INTEGER,
#       currency_pair   TEXT,
#       fx_rate         REAL
#   )
#
# Notes:
#   •  The quarterly split is deterministic – three equal quarters plus a
#      residual Q4 so that Σ(quarters) == annual figure exactly.
#   •  Several additional (irrelevant) fund categories and calendar years are
#      inserted to create plausible yet unnecessary data that the agent may
#      mistakenly explore.
# -----------------------------------------------------------------------------

random.seed(42)  # Reproducibility for noise data

###############################################################################
# Helper functions
###############################################################################

def create_connection(db_path: str) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    return sqlite3.connect(db_path)


def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Main tables -------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fund_categories (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fund_quarterly_reports (
            id              INTEGER PRIMARY KEY,
            category_id     INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            quarter         INTEGER NOT NULL,
            fair_value_mn   REAL NOT NULL,
            unfunded_mn     REAL NOT NULL,
            FOREIGN KEY(category_id) REFERENCES fund_categories(id)
        );
        """
    )

    # Distractor tables -------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS macro_economic_indicators (
            id              INTEGER PRIMARY KEY,
            calendar_year   INTEGER,
            indicator_name  TEXT,
            indicator_value REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS exchange_rates (
            id              INTEGER PRIMARY KEY,
            calendar_year   INTEGER,
            currency_pair   TEXT,
            fx_rate         REAL
        );
        """
    )

    conn.commit()


def _insert_categories(conn: sqlite3.Connection, category_names):
    cur = conn.cursor()
    cur.executemany("INSERT OR IGNORE INTO fund_categories(name) VALUES (?)", [(n,) for n in category_names])
    conn.commit()


def _get_category_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT id FROM fund_categories WHERE name = ?", (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    raise ValueError(f"Category '{name}' not found in DB (should have been inserted earlier).")


def _split_annual_to_quarterly(annual_value: float) -> Tuple[float, float, float, float]:
    """Split annual figure into 4 quarters – Q1-Q3 equal, Q4 residual."""
    base = round(annual_value / 4, 2)
    q1 = q2 = q3 = base
    q4 = round(annual_value - 3 * base, 2)  # ensures exact sum
    return q1, q2, q3, q4


def populate_core_finance_data(conn: sqlite3.Connection):
    """Insert quarterly rows for the core 4 fund categories and years 2010-2013."""
    # Annual data pulled from the scenario for 2011 & 2012; synthetic values for others.
    annual_data: Dict[Tuple[str, int], Tuple[float, float]] = {
        ("private_equity", 2012): (7680, 2778),
        ("private_equity", 2011): (8074, 3514),
        ("credit",          2012): (3927, 2843),
        ("credit",          2011): (3596, 3568),
        ("hedge",           2012): (2167, 2014),
        ("hedge",           2011): (3165, 2014),
        ("real_estate",     2012): (2006,  870),
        ("real_estate",     2011): (1531, 1613),

        # Extra years – values are generated to create more clutter
        ("private_equity", 2013): (random.randint(7000, 9000), random.randint(2500, 4000)),
        ("private_equity", 2010): (random.randint(6000, 8000), random.randint(2000, 3500)),
        ("credit",          2013): (random.randint(3500, 4500), random.randint(2500, 4000)),
        ("credit",          2010): (random.randint(3000, 4000), random.randint(2000, 3500)),
        ("hedge",           2013): (random.randint(2000, 3500), random.randint(1500, 2500)),
        ("hedge",           2010): (random.randint(2500, 3500), random.randint(1500, 2500)),
        ("real_estate",     2013): (random.randint(1800, 2500), random.randint(800,  1800)),
        ("real_estate",     2010): (random.randint(1500, 2200), random.randint(700,  1600)),

        # Irrelevant categories (more noise)
        ("venture_capital", 2012): (random.randint(1000, 2000), random.randint(300, 700)),
        ("venture_capital", 2011): (random.randint(900,  1800), random.randint(250, 650)),
        ("infrastructure", 2012):  (random.randint(2500, 3500), random.randint(900, 1200)),
        ("infrastructure", 2011):  (random.randint(2000, 3000), random.randint(800, 1100)),
    }

    # Ensure categories table is populated first
    unique_categories = sorted({cat for (cat, _year) in annual_data.keys()})
    _insert_categories(conn, unique_categories)

    cur = conn.cursor()

    # Expand annual data into quarterly rows
    rows_to_insert = []
    for (category, year), (fair_annual, unfunded_annual) in annual_data.items():
        q_fv = _split_annual_to_quarterly(fair_annual)
        q_un = _split_annual_to_quarterly(unfunded_annual)
        cat_id = _get_category_id(conn, category)
        for q_idx in range(4):
            rows_to_insert.append(
                (
                    cat_id,
                    year,
                    q_idx + 1,               # quarter 1-4
                    q_fv[q_idx],
                    q_un[q_idx],
                )
            )

    cur.executemany(
        """
        INSERT INTO fund_quarterly_reports (
            category_id, fiscal_year, quarter, fair_value_mn, unfunded_mn
        ) VALUES (?, ?, ?, ?, ?)
        """,
        rows_to_insert,
    )

    conn.commit()


def populate_distractor_tables(conn: sqlite3.Connection):
    """Fill macro_economic_indicators & exchange_rates with irrelevant data."""
    cur = conn.cursor()

    # Macro indicators --------------------------------------------------------
    indicators = [
        (2010, "GDP_GROWTH", 2.6),
        (2011, "GDP_GROWTH", 1.6),
        (2012, "GDP_GROWTH", 2.2),
        (2013, "GDP_GROWTH", 1.8),
        (2010, "UNEMPLOYMENT", 9.6),
        (2011, "UNEMPLOYMENT", 8.9),
        (2012, "UNEMPLOYMENT", 8.1),
        (2013, "UNEMPLOYMENT", 7.4),
    ]

    cur.executemany(
        "INSERT INTO macro_economic_indicators(calendar_year, indicator_name, indicator_value) VALUES (?,?,?)",
        indicators,
    )

    # FX rates ---------------------------------------------------------------
    fx_rows = [
        (2011, "EUR/USD", 1.39),
        (2012, "EUR/USD", 1.28),
        (2013, "EUR/USD", 1.33),
        (2011, "GBP/USD", 1.60),
        (2012, "GBP/USD", 1.58),
        (2013, "GBP/USD", 1.56),
    ]

    cur.executemany(
        "INSERT INTO exchange_rates(calendar_year, currency_pair, fx_rate) VALUES (?,?,?)",
        fx_rows,
    )

    conn.commit()

###############################################################################
# Main entry point
###############################################################################


def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # (Re)create DB -----------------------------------------------------------
    if os.path.exists(args.output):
        os.remove(args.output)  # start fresh to avoid duplication

    conn = create_connection(args.output)
    try:
        build_schema(conn)
        populate_core_finance_data(conn)
        populate_distractor_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
