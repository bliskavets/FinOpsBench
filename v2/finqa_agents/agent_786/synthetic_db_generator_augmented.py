import argparse
import sqlite3
from pathlib import Path
import random

"""
This *augmented* database generator intentionally introduces a richer schema
and additional (distracting) data so that solving the original task requires
navigating a more complicated environment.

Schema
------
financial_years
    year_id   INTEGER PRIMARY KEY      -- surrogate key
    year      INTEGER UNIQUE NOT NULL  -- calendar year (e.g., 2016)

metric_types
    metric_id    INTEGER PRIMARY KEY
    name         TEXT UNIQUE NOT NULL          -- e.g., "net_revenue"
    description  TEXT

financial_metrics
    year_id    INTEGER  REFERENCES financial_years(year_id)
    metric_id  INTEGER  REFERENCES metric_types(metric_id)
    amount_millions  REAL NOT NULL
    PRIMARY KEY (year_id, metric_id)

The *net revenue* figures for 2016 (1 542) and 2017 (1 469) are inserted to
preserve the ground-truth answer (−4.97 % when expressed relative to the later
year), while every other number is synthetic noise meant to distract a naïve
agent.
"""

def create_augmented_database(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Always re-generate from scratch for determinism & idempotency
    with sqlite3.connect(db_path) as con:
        cur = con.cursor()

        # Drop pre-existing tables if any
        cur.executescript(
            """
            DROP TABLE IF EXISTS financial_metrics;
            DROP TABLE IF EXISTS metric_types;
            DROP TABLE IF EXISTS financial_years;
            """
        )

        # Create core dimension tables
        cur.execute(
            """
            CREATE TABLE financial_years (
                year_id   INTEGER PRIMARY KEY,
                year      INTEGER UNIQUE NOT NULL
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE metric_types (
                metric_id    INTEGER PRIMARY KEY,
                name         TEXT UNIQUE NOT NULL,
                description  TEXT
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE financial_metrics (
                year_id          INTEGER NOT NULL,
                metric_id        INTEGER NOT NULL,
                amount_millions  REAL    NOT NULL,
                PRIMARY KEY (year_id, metric_id),
                FOREIGN KEY (year_id)   REFERENCES financial_years(year_id),
                FOREIGN KEY (metric_id) REFERENCES metric_types(metric_id)
            );
            """
        )

        # Populate years – make the dataset look more realistic & noisy
        years = list(range(2013, 2021))  # 2013-2020 inclusive
        cur.executemany("INSERT INTO financial_years (year) VALUES (?);", [(y,) for y in years])

        # Metrics we expose – the task only needs "net_revenue"
        metrics = [
            ("net_revenue", "Net revenue (USD millions)"),
            ("gross_revenue", "Gross revenue (USD millions)"),
            ("operating_income", "Operating income (USD millions)"),
            ("ebitda", "EBITDA (USD millions)"),
            ("net_income", "Net income (USD millions)"),
            ("total_assets", "Total assets (USD millions)")
        ]
        cur.executemany(
            "INSERT INTO metric_types (name, description) VALUES (?, ?);",
            metrics,
        )

        # Helper: map year → surrogate key, metric → id
        cur.execute("SELECT year_id, year FROM financial_years;")
        year_map = {row[1]: row[0] for row in cur.fetchall()}
        cur.execute("SELECT metric_id, name FROM metric_types;")
        metric_map = {row[1]: row[0] for row in cur.fetchall()}

        random.seed(42)  # deterministic synthetic noise

        rows_to_insert = []
        for year in years:
            yid = year_map[year]
            for metric_name in metric_map.keys():
                mid = metric_map[metric_name]

                if metric_name == "net_revenue" and year in (2016, 2017):
                    # Insert the ground-truth figures that underpin the task
                    value = 1542.0 if year == 2016 else 1469.0
                else:
                    # Generate synthetic but plausible-looking numbers
                    base = 1000 if metric_name != "total_assets" else 20000
                    noise = random.uniform(-200, 200)
                    trend = (year - 2013) * random.uniform(-10, 20)
                    value = max(50.0, base + noise + trend)
                rows_to_insert.append((yid, mid, round(value, 2)))

        cur.executemany(
            "INSERT INTO financial_metrics (year_id, metric_id, amount_millions) VALUES (?, ?, ?);",
            rows_to_insert,
        )

        con.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(Path(args.output))


if __name__ == "__main__":
    main()
