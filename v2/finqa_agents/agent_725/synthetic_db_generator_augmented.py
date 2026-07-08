import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helper functions to keep the generator logic readable
# ---------------------------------------------------------------------------


def _create_tables(cur: sqlite3.Cursor) -> None:
    """Create an augmented schema with multiple related tables."""
    # Table that stores the list of metrics (dimension)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
        """
    )

    # Table that stores yearly values for the metrics (fact)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
        """
    )

    # A purposely superfluous table – project capital expenditures
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            year INTEGER NOT NULL,
            capex_millions REAL NOT NULL
        );
        """
    )

    # Another noise table – macro economic indicators
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS macro_indicators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            indicator TEXT NOT NULL,
            year INTEGER NOT NULL,
            value REAL NOT NULL
        );
        """
    )


# ---------------------------------------------------------------------------
# Data insertion helpers
# ---------------------------------------------------------------------------


def _insert_metrics(cur: sqlite3.Cursor, metric_names: List[str]) -> None:
    cur.executemany("INSERT OR IGNORE INTO metrics (name) VALUES (?);", [(m,) for m in metric_names])


def _get_metric_id(cur: sqlite3.Cursor, metric_name: str) -> int:
    row = cur.execute("SELECT id FROM metrics WHERE name = ?;", (metric_name,)).fetchone()
    if not row:
        raise ValueError(f"Metric '{metric_name}' not found in DB (was it inserted?)")
    return row[0]


def _insert_yearly_financials(cur: sqlite3.Cursor, records: List[Tuple[str, int, float]]) -> None:
    """
    records: list of (metric_name, year, value)
    """
    for metric_name, year, val in records:
        metric_id = _get_metric_id(cur, metric_name)
        cur.execute(
            "INSERT INTO yearly_financials (metric_id, year, amount_millions) VALUES (?, ?, ?);",
            (metric_id, year, val),
        )


def _insert_noise_data(cur: sqlite3.Cursor) -> None:
    # Insert some project cap-ex rows that are irrelevant to the task
    project_names = [
        "ERP Upgrade",
        "Warehouse Automation",
        "Sustainability Initiative",
        "AI Supply-Chain Optimisation",
    ]
    for year in range(2010, 2015):
        for name in project_names:
            capex = round(random.uniform(10, 250), 2)
            cur.execute(
                "INSERT INTO projects (name, year, capex_millions) VALUES (?, ?, ?);",
                (name, year, capex),
            )

    # Insert macro indicators (completely irrelevant)
    indicators = ["GDP_Growth", "CPI", "Unemployment_Rate", "10Y_Treasury_Yield"]
    for year in range(2005, 2020):
        for ind in indicators:
            val = round(random.uniform(-2.0, 8.0), 2)
            cur.execute(
                "INSERT INTO macro_indicators (indicator, year, value) VALUES (?, ?, ?);",
                (ind, year, val),
            )


# ---------------------------------------------------------------------------
# Main generator logic
# ---------------------------------------------------------------------------


def create_database(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Schema
    _create_tables(cur)

    # 2. Dimension data – metrics that will intentionally include many names
    metric_names = [
        "cash_flow",
        "revenue",
        "net_income",
        "operating_margin",
        "eps",
        "free_cash_flow",
    ]
    _insert_metrics(cur, metric_names)

    # 3. Fact table – include correct cash-flow numbers plus a lot of distractors
    key_financial_rows = [
        ("cash_flow", 2011, 1001),
        ("cash_flow", 2012, 1225),
        ("cash_flow", 2013, 1170),
        # Other years (noise)
        ("cash_flow", 2010, 950),
        ("cash_flow", 2014, 1308),
    ]

    # Add distractor metrics for the same years
    for year in [2011, 2012, 2013]:
        key_financial_rows.append(("revenue", year, random.randint(5000, 8000)))
        key_financial_rows.append(("net_income", year, random.randint(400, 900)))
        key_financial_rows.append(("operating_margin", year, round(random.uniform(8.0, 20.0), 2)))

    _insert_yearly_financials(cur, key_financial_rows)

    # 4. Noise tables
    _insert_noise_data(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Output path for the generated SQLite database.",
    )
    args = parser.parse_args()

    db_path = Path(args.output).resolve()

    # Ensure idempotency – remove an existing DB before re-creating it
    if db_path.exists():
        db_path.unlink()

    create_database(db_path)
    print(f"Augmented synthetic DB created at {db_path}")


if __name__ == "__main__":
    main()
