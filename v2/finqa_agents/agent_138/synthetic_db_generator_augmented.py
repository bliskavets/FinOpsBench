import argparse
import random
import sqlite3
from typing import Dict, List

# ---------------------------------------------------------------------------
# This script builds an "augmented" version of the synthetic finance database.
# The schema is intentionally more granular than the simple version so that
# retrieving the right value requires a couple of hops (segment -> metric ->
# year).
# ---------------------------------------------------------------------------

# Core years we care about for the question – keep the same correct numbers
SPACE_SYSTEMS_NET_SALES = {
    2014: 9202,
    2015: 9105,
    2016: 9409,
}

# Additional years to make the DB look more realistic / distractors
EXTRA_YEARS = [2012, 2013, 2017, 2018]

# Segments to populate (the answer relies on the "Space Systems" segment)
SEGMENTS = [
    "Space Systems",               # the one we need
    "Aeronautics",
    "Missiles & Fire Control",
    "Rotary & Mission Systems",
]

# Metrics that will be available.  Net sales is the one that matters; the rest
# are simply noise so that the agent must choose the correct metric.
METRICS = {
    "net_sales": "USD millions",
    "operating_profit": "USD millions",
    "operating_margin": "percent",
    "backlog": "USD millions",
}


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Dimension tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            unit TEXT
        );
        """
    )

    # Fact table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(id),
            FOREIGN KEY (year_id)    REFERENCES years(id)
        );
        """
    )

    conn.commit()


def populate_dimensions(conn: sqlite3.Connection):
    cur = conn.cursor()

    # insert years
    all_years = list(SET_YEARS())
    cur.executemany("INSERT OR IGNORE INTO years (year) VALUES (?);", [(y,) for y in all_years])

    # insert segments
    cur.executemany("INSERT OR IGNORE INTO segments (name) VALUES (?);", [(s,) for s in SEGMENTS])

    # insert metrics
    cur.executemany(
        "INSERT OR IGNORE INTO metrics (name, unit) VALUES (?, ?);",
        [(m, u) for m, u in METRICS.items()],
    )

    conn.commit()


def SET_YEARS() -> List[int]:
    # Helper so we do not duplicate the logic
    return sorted(set(list(SPACE_SYSTEMS_NET_SALES.keys()) + EXTRA_YEARS))


def _get_id(cur: sqlite3.Cursor, table: str, column: str, value):
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?;", (value,))
    res = cur.fetchone()
    if res is None:
        raise RuntimeError(f"Value '{value}' not found in table '{table}'.")
    return res[0]


def populate_facts(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Pre-fetch IDs for speed
    segment_ids: Dict[str, int] = {s: _get_id(cur, "segments", "name", s) for s in SEGMENTS}
    metric_ids: Dict[str, int] = {m: _get_id(cur, "metrics", "name", m) for m in METRICS}
    year_ids: Dict[int, int] = {y: _get_id(cur, "years", "year", y) for y in SET_YEARS()}

    # 1) Populate the values that matter (Space Systems – net sales)
    for year, val in SPACE_SYSTEMS_NET_SALES.items():
        cur.execute(
            """
            INSERT INTO financial_values (segment_id, metric_id, year_id, value)
            VALUES (?, ?, ?, ?);
            """,
            (
                segment_ids["Space Systems"],
                metric_ids["net_sales"],
                year_ids[year],
                val,
            ),
        )

    # 2) Populate distractor data
    random.seed(42)
    for segment in SEGMENTS:
        for metric in METRICS:
            # Skip already inserted factual records to avoid PK clashes.
            if segment == "Space Systems" and metric == "net_sales":
                continue
            for year in SET_YEARS():
                value = generate_fake_value(metric)
                cur.execute(
                    "INSERT INTO financial_values (segment_id, metric_id, year_id, value) VALUES (?,?,?,?);",
                    (
                        segment_ids[segment],
                        metric_ids[metric],
                        year_ids[year],
                        value,
                    ),
                )

    conn.commit()


def generate_fake_value(metric_name: str) -> float:
    """Return a pseudo-random but metric-looking value for distractor rows."""
    if metric_name == "net_sales":
        return random.randint(5000, 15000)
    elif metric_name == "operating_profit":
        return random.randint(200, 2000)
    elif metric_name == "operating_margin":
        return round(random.uniform(5, 20), 1)  # percent
    elif metric_name == "backlog":
        return random.randint(10000, 40000)
    else:
        return random.random() * 1000


def create_schema_and_load(conn: sqlite3.Connection):
    """High-level helper that creates the whole schema and populates it."""
    create_schema(conn)
    populate_dimensions(conn)
    populate_facts(conn)


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite database for Space Systems financial metrics."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema_and_load(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
