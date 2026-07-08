import argparse
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:
    """Create a *richer* schema than the minimal one used previously.

    The data model is deliberately split into two tables that introduce an
    additional hop between the conceptual ideas (a *metric* such as
    "stock-based compensation expense") and its numeric observation for a
    given fiscal year.  This indirection allows us to add many unrelated
    metrics and years, thereby increasing the search space for an agent.

        – metrics (metric_id PK, metric_name UNIQUE)
        – yearly_metric_values (id PK, metric_id FK, fiscal_year, amount)
    """
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT    NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS yearly_metric_values (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id   INTEGER NOT NULL REFERENCES metrics(metric_id),
            fiscal_year INTEGER NOT NULL,
            amount      REAL    NOT NULL,
            UNIQUE(metric_id, fiscal_year)
        );
        """
    )

# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

# Core figures that are required to answer the audit question.  For 2015–2017
# the expense is 11 (USD millions) and the corresponding income-tax benefit is
# –4.  We add a few other years and distracting metrics to make the dataset
# less trivial to navigate.
CORE_DATA = {
    "stock_based_compensation": {
        2014: 12,
        2015: 11,
        2016: 11,
        2017: 11,
        2018: 13,
    },
    "income_tax_benefit_on_stock_comp": {
        2014: -4,
        2015: -4,
        2016: -4,
        2017: -4,
        2018: -5,
    },
    # Distraction metrics ----------------------------------------------------
    "marketing_expense": {
        2015: 30,
        2016: 32,
        2017: 35,
    },
    "income_tax_benefit_marketing": {
        2015: -10,
        2016: -11,
        2017: -12,
    },
    "stock_based_compensation_net_of_tax": {
        2015: 7,
        2016: 7,
        2017: 7,
    },
}


def populate_data(conn: sqlite3.Connection) -> None:
    """Insert the synthetic metrics along with their yearly observations."""
    # 1) Create (or fetch) metric IDs ------------------------------------------------
    metric_to_id = {}
    for metric_name in CORE_DATA.keys():
        cur = conn.execute(
            "INSERT OR IGNORE INTO metrics(metric_name) VALUES (?);", (metric_name,)
        )
        # Fetch the metric_id (either newly inserted or pre-existing)
        cur = conn.execute(
            "SELECT metric_id FROM metrics WHERE metric_name = ?;", (metric_name,)
        )
        metric_to_id[metric_name] = cur.fetchone()[0]

    # 2) Insert yearly metric values -------------------------------------------------
    for metric_name, yearly_values in CORE_DATA.items():
        metric_id = metric_to_id[metric_name]
        rows = [
            (metric_id, year, amount)
            for year, amount in yearly_values.items()
        ]
        conn.executemany(
            """
            INSERT OR REPLACE INTO yearly_metric_values (metric_id, fiscal_year, amount)
            VALUES (?, ?, ?);
            """,
            rows,
        )

# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database for the scenario."
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Ensure parent directory exists so that sqlite can create the file.
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
        conn.commit()
        print(f"Augmented synthetic database created at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
