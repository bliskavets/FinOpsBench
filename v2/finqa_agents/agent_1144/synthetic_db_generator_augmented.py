import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# This *augmented* database adds several extra tables, relationships and rows
# (including misleading / irrelevant rows) so that the path to the correct
# answer requires multiple hops when used together with the augmented tool
# layer.  Nevertheless, the correct figures are still present and reachable.
# ---------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # "stock compensation plan" universe -----------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plans (
            plan_id      INTEGER PRIMARY KEY,
            plan_name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS components (
            component_id    INTEGER PRIMARY KEY,
            component_name  TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plan_component_expense (
            plan_id         INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            component_id    INTEGER NOT NULL,
            amount_millions REAL    NOT NULL,
            PRIMARY KEY (plan_id, fiscal_year, component_id),
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id),
            FOREIGN KEY(component_id) REFERENCES components(component_id)
        );
        """
    )

    # Additional noise (market metrics, other plans, etc.) -------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS market_metrics (
            fiscal_year  INTEGER NOT NULL,
            metric       TEXT    NOT NULL,
            min_value    REAL    NOT NULL,
            max_value    REAL    NOT NULL,
            PRIMARY KEY (fiscal_year, metric)
        );
        """
    )

    conn.commit()


def populate_reference_data(conn: sqlite3.Connection) -> None:
    """Insert base reference rows for plans and components."""
    cur = conn.cursor()

    # Plans ---------------------------------------------------
    plans: List[Tuple[int, str]] = [
        (1, "MAA Stock Compensation Plan"),
        (2, "Executive Bonus Plan"),       # noise plan
    ]
    cur.executemany("INSERT OR IGNORE INTO plans(plan_id, plan_name) VALUES (?, ?);", plans)

    # Components ----------------------------------------------
    components: List[Tuple[int, str]] = [
        (1, "restricted_stock"),
        (2, "stock_options"),
        (3, "cash_settlement"),
        (4, "performance_units"),
        (5, "cash_bonus"),  # used by noise plan
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO components(component_id, component_name) VALUES (?, ?);",
        components,
    )

    conn.commit()


def populate_expense_data(conn: sqlite3.Connection) -> None:
    """Populate detailed component-level expenses.

    The breakdown is chosen such that the *total* for the MAA plan equals
    6.9, 12.2 and 10.8 (millions) for 2015-2017 respectively, matching the
    narrative in the scenario.  An additional, irrelevant plan is inserted to
    increase noise in the database.
    """
    cur = conn.cursor()

    # Helper for id lookup ---------------------------------------------------
    def cid(name: str) -> int:
        r = cur.execute("SELECT component_id FROM components WHERE component_name = ?;", (name,)).fetchone()
        assert r, f"Component '{name}' missing"
        return int(r[0])

    # -----------------------------------------------------------------------
    maa_plan_id = 1
    bonus_plan_id = 2

    entries: List[Tuple[int, int, int, float]] = []

    # MAA Stock Compensation Plan -------------------------------------------
    # 2015 total = 6.9
    entries += [
        (maa_plan_id, 2015, cid("restricted_stock"), 4.0),
        (maa_plan_id, 2015, cid("stock_options"),      2.0),
        (maa_plan_id, 2015, cid("cash_settlement"),    0.9),
    ]
    # 2016 total = 12.2
    entries += [
        (maa_plan_id, 2016, cid("restricted_stock"), 7.0),
        (maa_plan_id, 2016, cid("stock_options"),      3.7),
        (maa_plan_id, 2016, cid("cash_settlement"),    1.5),
    ]
    # 2017 total = 10.8
    entries += [
        (maa_plan_id, 2017, cid("restricted_stock"), 6.0),
        (maa_plan_id, 2017, cid("stock_options"),      3.0),
        (maa_plan_id, 2017, cid("cash_settlement"),    1.8),
    ]

    # Executive Bonus Plan (noise) ------------------------------------------
    # Values chosen arbitrarily and *not* needed for the correct answer.
    entries += [
        (bonus_plan_id, 2015, cid("cash_bonus"), 3.0),
        (bonus_plan_id, 2016, cid("cash_bonus"), 3.5),
        (bonus_plan_id, 2017, cid("cash_bonus"), 3.2),
    ]

    cur.executemany(
        """
        INSERT OR REPLACE INTO plan_component_expense(plan_id, fiscal_year, component_id, amount_millions)
        VALUES (?, ?, ?, ?);
        """,
        entries,
    )

    # -----------------------------------------------------------------------
    # Populate market metrics (pure distraction) ----------------------------
    market_entries: List[Tuple[int, str, float, float]] = [
        (2015, "risk_free_rate", 0.0010, 0.0105),
        (2016, "risk_free_rate", 0.0049, 0.0127),
        (2017, "risk_free_rate", 0.0065, 0.0157),
        (2015, "volatility", 0.1541, 0.1604),
        (2016, "volatility", 0.1841, 0.1945),
        (2017, "volatility", 0.2043, 0.2185),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO market_metrics(fiscal_year, metric, min_value, max_value) VALUES (?, ?, ?, ?);",
        market_entries,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance DB for the Stock-Comp scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # always start clean for reproducibility

    conn = sqlite3.connect(str(db_path))

    try:
        create_schema(conn)
        populate_reference_data(conn)
        populate_expense_data(conn)
    finally:
        conn.close()

    print(f"Synthetic augmented database created at '{db_path.resolve()}'")


if __name__ == "__main__":
    main()
