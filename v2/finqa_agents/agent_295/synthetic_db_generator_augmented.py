import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

"""
synthetic_db_generator_augmented.py
----------------------------------
Build a *richer* synthetic SQLite database than the minimal version.  The goal
is to introduce additional structure and distracting (yet realistic-looking)
data so that answering the question requires following a specific multi-hop
path via abstractions supplied in *tools_augmented.py*.

Key design choices
------------------
1.  Normalised schema:   dimension tables *years* and *metrics* plus the
    fact-table *yearly_financials*.
2.  Amounts are stored in **thousands** of USD whereas the disclosure speaks
    in millions.  Any consumer must therefore convert the scale.
3.  Extra, irrelevant tables (*quarterly_financials*, *exchange_rates*) are
    seeded to enlarge search space and add noise.
4.  Additional metrics/years are included so naïve heuristics (e.g. “latest
    row wins”) fail more often.
"""
################################################################################
# Helper functions
################################################################################

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create a fresh SQLite database at *db_path*.  If a file already exists it
    is removed to guarantee a clean build."""
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    if os.path.exists(db_path):
        os.remove(db_path)
    return sqlite3.connect(db_path)


def execute_script(conn: sqlite3.Connection, script: str):
    cur = conn.cursor()
    cur.executescript(script)
    conn.commit()


def build_schema(conn: sqlite3.Connection):
    schema_sql = """
    PRAGMA foreign_keys = ON;

    /* Dimension tables */
    CREATE TABLE years (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        fiscal_year INTEGER UNIQUE NOT NULL,
        note        TEXT
    );

    CREATE TABLE metrics (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT UNIQUE NOT NULL,
        description TEXT
    );

    /* Core fact table – amounts kept in *thousands* of USD */
    CREATE TABLE yearly_financials (
        year_id         INTEGER NOT NULL,
        metric_id       INTEGER NOT NULL,
        amount_thousand REAL    NOT NULL,
        currency        TEXT    DEFAULT 'USD',
        PRIMARY KEY (year_id, metric_id),
        FOREIGN KEY (year_id)   REFERENCES years(id),
        FOREIGN KEY (metric_id) REFERENCES metrics(id)
    );

    /* Additional tables purely for distraction */
    CREATE TABLE quarterly_financials (
        year_id         INTEGER,
        quarter         INTEGER,       -- 1..4
        metric_id       INTEGER,
        amount_thousand REAL,
        currency        TEXT DEFAULT 'USD',
        PRIMARY KEY (year_id, quarter, metric_id),
        FOREIGN KEY (year_id)   REFERENCES years(id),
        FOREIGN KEY (metric_id) REFERENCES metrics(id)
    );

    CREATE TABLE exchange_rates (
        currency_code   TEXT PRIMARY KEY,
        usd_per_unit    REAL
    );
    """
    execute_script(conn, schema_sql)


def seed_static_dimensions(conn: sqlite3.Connection) -> Tuple[Dict[int, int], Dict[str, int]]:
    """Insert rows into *years* and *metrics*.  Return helper maps
        (year -> year_id) and (metric_name -> metric_id)."""
    cur = conn.cursor()

    years_to_insert: List[int] = [2010, 2011, 2012, 2013, 2014, 2015]  # include noise years
    for yr in years_to_insert:
        cur.execute("INSERT INTO years (fiscal_year, note) VALUES (?, ?);", (yr, f"Synthetic FY{yr}"))

    metric_names: List[str] = [
        "cash_provided_by_operating_activities",
        "free_cash_flow",
        "purchases_of_property_and_equipment",
        "proceeds_from_sales_of_property_and_equipment",
        "ebitda",        # decoy
        "net_income"     # decoy
    ]
    for m in metric_names:
        cur.execute("INSERT INTO metrics (name, description) VALUES (?, ?);", (m, f"Synthetic description for {m}"))

    conn.commit()

    # Helper maps
    cur.execute("SELECT id, fiscal_year FROM years;")
    year_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, name FROM metrics;")
    metric_map = {row[1]: row[0] for row in cur.fetchall()}

    return year_map, metric_map


def to_thousand(amount_million: float) -> float:
    """Convert *millions* of USD to *thousands* of USD."""
    return amount_million * 1000.0


def seed_yearly_financials(conn: sqlite3.Connection, year_map: Dict[int, int], metric_map: Dict[str, int]):
    """Populate *yearly_financials* with both relevant metrics and decoys."""
    # Disclosure data – amounts in millions of dollars
    disclosure_data: Dict[int, Dict[str, float]] = {
        2012: {
            "cash_provided_by_operating_activities": 1513.8,
            "free_cash_flow": 639.0,
            "purchases_of_property_and_equipment": -903.5,
            "proceeds_from_sales_of_property_and_equipment": 28.7,
        },
        2013: {
            "cash_provided_by_operating_activities": 1548.2,
            "free_cash_flow": 691.3,
            "purchases_of_property_and_equipment": -880.8,
            "proceeds_from_sales_of_property_and_equipment": 23.9,
        },
        2014: {
            "cash_provided_by_operating_activities": 1529.8,
            "free_cash_flow": 703.0,
            "purchases_of_property_and_equipment": -862.5,
            "proceeds_from_sales_of_property_and_equipment": 35.7,
        },
        # 2015 added as noise
        2015: {
            "cash_provided_by_operating_activities": 1600.0,
            "free_cash_flow": 750.0,
            "purchases_of_property_and_equipment": -870.0,
            "proceeds_from_sales_of_property_and_equipment": 33.0,
        },
    }

    # Decoy EBITDA / net income (also in millions)
    decoy_values: Dict[int, Dict[str, float]] = {
        2012: {"ebitda": 1200.0, "net_income": 400.0},
        2013: {"ebitda": 1250.0, "net_income": 410.0},
        2014: {"ebitda": 1230.0, "net_income": 390.0},
        2015: {"ebitda": 1280.0, "net_income": 420.0},
    }

    cur = conn.cursor()
    for year, metrics in disclosure_data.items():
        metrics_combined = {**metrics, **decoy_values.get(year, {})}
        for metric_name, amount_mil in metrics_combined.items():
            year_id = year_map[year]
            metric_id = metric_map[metric_name]
            amount_thousand = to_thousand(amount_mil)
            cur.execute(
                "INSERT INTO yearly_financials (year_id, metric_id, amount_thousand) VALUES (?, ?, ?);",
                (year_id, metric_id, amount_thousand),
            )

    conn.commit()


def disclosure_data_stub(year: int, metric: str) -> float:
    """Return approximate annual disclosure figure in *millions*.  Used only for
    constructing noisy quarterly data."""
    mapping: Dict[int, Dict[str, float]] = {
        2012: {
            "cash_provided_by_operating_activities": 1513.8,
            "free_cash_flow": 639.0,
        },
        2013: {
            "cash_provided_by_operating_activities": 1548.2,
            "free_cash_flow": 691.3,
        },
        2014: {
            "cash_provided_by_operating_activities": 1529.8,
            "free_cash_flow": 703.0,
        },
        2015: {
            "cash_provided_by_operating_activities": 1600.0,
            "free_cash_flow": 750.0,
        },
    }
    return mapping.get(year, {}).get(metric, 1000.0)  # 1000 as fallback


def seed_miscellaneous(conn: sqlite3.Connection, year_map: Dict[int, int], metric_map: Dict[str, int]):
    """Populate quarterly data & FX rates – purely distractions."""
    import random

    cur = conn.cursor()

    for year in [2012, 2013, 2014, 2015]:
        year_id = year_map[year]
        for q in range(1, 5):
            for metric_name in ("cash_provided_by_operating_activities", "free_cash_flow"):
                metric_id = metric_map[metric_name]
                base_thousand = to_thousand(disclosure_data_stub(year, metric_name))
                noise = random.randint(-20000, 20000)  # ±20 million (in thousands)
                amount = base_thousand / 4 + noise
                cur.execute(
                    "INSERT OR REPLACE INTO quarterly_financials (year_id, quarter, metric_id, amount_thousand) "
                    "VALUES (?, ?, ?, ?);",
                    (year_id, q, metric_id, amount),
                )

    # Simple FX table – irrelevant to the task
    cur.executemany(
        "INSERT INTO exchange_rates (currency_code, usd_per_unit) VALUES (?, ?);",
        [
            ("USD", 1.0),
            ("EUR", 1.12),
            ("CAD", 0.78),
        ],
    )

    conn.commit()

################################################################################
# Main entry-point
################################################################################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be created",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        build_schema(conn)
        year_map, metric_map = seed_static_dimensions(conn)
        seed_yearly_financials(conn, year_map, metric_map)
        seed_miscellaneous(conn, year_map, metric_map)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
