import argparse
import sqlite3
import random
import itertools

"""
Augmented Synthetic Database Generator
=====================================
This script creates a substantially more involved SQLite database than the
minimal one from **synthetic_db_generator.py**.  The layout mimics a realistic
financial-reporting warehouse in which yearly 10-K / 10-Q style reports are
stored, each containing many line items.  The specific numbers needed to
answer our target question (the amounts for the metric
"interest net of capitalized interest" in 2016 and 2017) are still present but
now reside three joins away from the year dimension, forcing an agent to take
several hops – year ➜ report ➜ line item – to surface the figures.

Schema
------
1. years(year_id PK, calendar_year INT UNIQUE)
2. metrics(metric_id PK, name TEXT UNIQUE, category TEXT)
3. reports(report_id PK, year_id FK -> years, report_type TEXT)
4. line_items(line_item_id PK, report_id FK -> reports, metric_id FK -> metrics,
              amount REAL, unit TEXT)

Additional decoy rows are inserted for numerous other metrics so that an agent
cannot trivially fetch every record and pick the first.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            year_id INTEGER PRIMARY KEY,
            calendar_year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            metric_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            category TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reports (
            report_id INTEGER PRIMARY KEY,
            year_id INTEGER NOT NULL,
            report_type TEXT NOT NULL,
            FOREIGN KEY (year_id) REFERENCES years(year_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS line_items (
            line_item_id INTEGER PRIMARY KEY,
            report_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            unit TEXT DEFAULT 'USD_thousands',
            FOREIGN KEY (report_id) REFERENCES reports(report_id),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )

    conn.commit()


def seed_dimension_tables(conn: sqlite3.Connection):
    """Populate dimension tables *years* and *metrics*."""
    cur = conn.cursor()

    # Years 2014-2019 to add noise
    year_rows = [(yr,) for yr in range(2014, 2020)]
    cur.executemany(
        "INSERT OR IGNORE INTO years(calendar_year) VALUES (?);",
        year_rows,
    )

    # Metric master list with many decoys
    metric_names = [
        "interest expense gross",
        "interest income",
        "interest net of capitalized interest",  # <- our target metric
        "capital expenditures",
        "depreciation, depletion and amortization",
        "income taxes net of refunds received",
        "operating revenue",
        "operating expenses",
        "net income (loss)",
        "earnings per share basic",
        "earnings per share diluted",
    ]

    categories = {
        "interest": [
            "interest expense gross",
            "interest income",
            "interest net of capitalized interest",
        ],
        "taxes": ["income taxes net of refunds received"],
        "operations": [
            "operating revenue",
            "operating expenses",
            "capital expenditures",
            "depreciation, depletion and amortization",
        ],
        "profitability": [
            "net income (loss)",
            "earnings per share basic",
            "earnings per share diluted",
        ],
    }

    metric_rows = []
    for m in metric_names:
        # find category in dict
        cat = next((k for k, v in categories.items() if m in v), "other")
        metric_rows.append((m, cat))

    cur.executemany(
        "INSERT OR IGNORE INTO metrics(name, category) VALUES (?, ?);",
        metric_rows,
    )

    conn.commit()


def seed_fact_tables(conn: sqlite3.Connection):
    """Populate reports and line_items with both signal and decoy data."""
    cur = conn.cursor()

    # Map calendar_year → year_id
    cur.execute("SELECT year_id, calendar_year FROM years;")
    year_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # Create one consolidated annual report for each year 2014–2019
    report_rows = []
    for yr in range(2014, 2020):
        report_rows.append((year_id_map[yr], "10-K"))
    cur.executemany(
        "INSERT INTO reports(year_id, report_type) VALUES (?, ?);",
        report_rows,
    )

    # Map report_id by year for convenience
    cur.execute(
        "SELECT r.report_id, y.calendar_year FROM reports r JOIN years y ON r.year_id = y.year_id;"
    )
    report_id_by_year = {row[1]: row[0] for row in cur.fetchall()}

    # Obtain metric_id mapping
    cur.execute("SELECT metric_id, name FROM metrics;")
    metric_id_map = {row[1]: row[0] for row in cur.fetchall()}

    ###############################################
    # Insert line items – real + random decoys    #
    ###############################################
    random.seed(42)
    line_item_rows = []

    # --- TRUE SIGNAL VALUES (needed for the answer) --- #
    true_values = {
        2017: 275305,
        2016: 252030,
        2015: 222088,
    }

    target_metric_id = metric_id_map["interest net of capitalized interest"]
    for yr, amt in true_values.items():
        report_id = report_id_by_year[yr]
        line_item_rows.append(
            (report_id, target_metric_id, amt, "USD_thousands")
        )

    # --- ADDITIONAL VALUES FOR THE SAME METRIC (noise) --- #
    # Insert quarterly reports with slightly different amounts to act as traps.
    for yr in (2016, 2017):
        for q in ("Q1", "Q2", "Q3", "Q4"):
            # create separate quarterly report rows first
            cur.execute(
                "INSERT INTO reports(year_id, report_type) VALUES (?, ?);",
                (year_id_map[yr], f"10-Q-{q}"),
            )
            q_report_id = cur.lastrowid
            noisy_amt = true_values[yr] * random.uniform(0.20, 0.40)
            line_item_rows.append(
                (q_report_id, target_metric_id, noisy_amt, "USD_thousands")
            )

    # --- Populate lots of decoy metrics for every report --- #
    decoy_metrics = [
        m for m in metric_id_map.keys() if m != "interest net of capitalized interest"
    ]
    for report_id in report_id_by_year.values():
        for m_name in decoy_metrics:
            metric_id = metric_id_map[m_name]
            # fabricate a pseudo-realistic amount
            amount = random.randint(5000, 500000)
            line_item_rows.append((report_id, metric_id, amount, "USD_thousands"))

    # Bulk insert all line items
    cur.executemany(
        """
        INSERT INTO line_items(report_id, metric_id, amount, unit)
        VALUES (?, ?, ?, ?);
        """,
        line_item_rows,
    )

    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        seed_dimension_tables(conn)
        seed_fact_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination SQLite database file.",
    )
    args = parser.parse_args()
    main(args.output)
