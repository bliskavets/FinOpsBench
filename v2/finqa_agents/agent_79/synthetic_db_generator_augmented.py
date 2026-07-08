import sqlite3
import argparse
import random

"""
synthetic_db_generator_augmented.py
-------------------------------------------------------------
This script creates a richer / noisier SQLite database than the
original `synthetic_db_generator.py`.  The schema is normalised and
contains several additional tables that are **NOT** required to
answer the target question, but are intended to make the environment
harder for an autonomous agent.  

Key design choices for added complexity:
1.  A star-schema structure (Years <-> Metrics <-> MetricValues) rather
    than a single wide table.  This forces the agent to perform at
    least two joins or to use helper tools that perform the joins.
2.  Additional, irrelevant metrics as "decoys" (e.g., revenue, EBIT,
    head-count) for every year.
3.  A completely separate set of tables representing *divisions* and
    their own metrics that are unrelated to the question.

Nevertheless, the critical data required for the answer (ATOI values
for 2013 and 2014) are still present and correct inside the
MetricValues table so that the correct tool chain can retrieve them.
"""

# ---------------------------------------------------------------------------
# Synthetic data reflecting the scenario narrative (all figures in millions)
# ---------------------------------------------------------------------------
CORE_FINANCIALS = {
    2013: {
        "third_party_sales": 1951,
        "atoi": 167,
        "revenue": 2350,
        "ebit": 210,
        "headcount": 12000,
    },
    2014: {
        "third_party_sales": 2021,
        "atoi": 180,
        "revenue": 2500,
        "ebit": 225,
        "headcount": 12120,
    },
    2015: {
        "third_party_sales": 1882,
        "atoi": 166,
        "revenue": 2400,
        "ebit": 200,
        "headcount": 11950,
    },
}

# Some irrelevant division-level numbers for distraction
DIVISIONS = [
    ("Aerospace"),
    ("Building_Construction"),
    ("Industrial_Gas_Turbine"),
]

DIVISION_METRICS = ["sales", "margin", "capex"]

random.seed(42)  # deterministic synthetic noise


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Dimension tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year   INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL,
            unit     TEXT DEFAULT 'USD_mn'
        );
        """
    )

    # Fact table (many-to-many)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_values (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id    INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            value      REAL NOT NULL,
            currency   TEXT DEFAULT 'USD',
            FOREIGN KEY(year_id)  REFERENCES years(id),
            FOREIGN KEY(metric_id) REFERENCES metrics(id),
            UNIQUE(year_id, metric_id)
        );
        """
    )

    # Additional noise tables -------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS divisions (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS division_metrics (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            division_id   INTEGER NOT NULL,
            year_id       INTEGER NOT NULL,
            metric_name   TEXT NOT NULL,
            value         REAL NOT NULL,
            UNIQUE(division_id, year_id, metric_name),
            FOREIGN KEY(division_id) REFERENCES divisions(id),
            FOREIGN KEY(year_id)     REFERENCES years(id)
        );
        """
    )

    conn.commit()


def populate_core_financials(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert years
    for yr in CORE_FINANCIALS.keys():
        cur.execute("INSERT OR IGNORE INTO years(year) VALUES (?);", (yr,))

    # Insert metrics
    for metric in {m for year_dict in CORE_FINANCIALS.values() for m in year_dict}:
        cur.execute(
            "INSERT OR IGNORE INTO metrics(name) VALUES (?);",
            (metric,),
        )

    # Map helpers
    cur.execute("SELECT id, year FROM years;")
    year_id_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, name FROM metrics;")
    metric_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # Insert metric values
    records = []
    for yr, data in CORE_FINANCIALS.items():
        for metric_name, value in data.items():
            records.append(
                (
                    year_id_map[yr],
                    metric_id_map[metric_name],
                    value,
                    "USD",
                )
            )

    cur.executemany(
        """
        INSERT OR REPLACE INTO metric_values(year_id, metric_id, value, currency)
        VALUES (?, ?, ?, ?);
        """,
        records,
    )

    conn.commit()


def populate_division_noise(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert divisions
    for d in DIVISIONS:
        cur.execute("INSERT OR IGNORE INTO divisions(name) VALUES (?);", (d,))

    # Map helpers
    cur.execute("SELECT id, name FROM divisions;")
    div_map = {row[1]: row[0] for row in cur.fetchall()}
    cur.execute("SELECT id, year FROM years;")
    year_map = {row[1]: row[0] for row in cur.fetchall()}

    # Generate random values for each division-metric-year combo
    records = []
    for div in DIVISIONS:
        for yr in CORE_FINANCIALS.keys():
            for metric in DIVISION_METRICS:
                # produce deterministic but noisy data
                val = random.uniform(50, 500)
                records.append((div_map[div], year_map[yr], metric, round(val, 2)))

    cur.executemany(
        """
        INSERT OR REPLACE INTO division_metrics(division_id, year_id, metric_name, value)
        VALUES (?, ?, ?, ?);
        """,
        records,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file to create (overwritten if exists)",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)

    # Build the schema and insert data
    create_schema(conn)
    populate_core_financials(conn)
    populate_division_noise(conn)

    conn.close()


if __name__ == "__main__":
    main()
