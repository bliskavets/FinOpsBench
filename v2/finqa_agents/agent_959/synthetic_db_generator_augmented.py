import argparse
import sqlite3
import os
import random
from typing import List, Tuple

# ----------------------------- Helper data -----------------------------
SEGMENTS = [
    "Ingalls",
    "Newport News",
    "Technical Solutions",
    "International Services",
]

METRICS = [
    "operating_income",  # the only metric actually needed to answer the question
    "revenue",
    "ebitda",
    "backlog",
]

# Ground-truth operating income values for Technical Solutions (in millions)
TECH_SOLUTIONS_OI: List[Tuple[int, float]] = [
    (2016, 8.0),
    (2017, 21.0),
    (2018, 32.0),
    (2019, 30.0),  # an extra year to add distraction
]

# ----------------------------- Core logic -----------------------------

def _ensure_fresh_db(path: str):
    """Delete an existing DB file so that we always start from scratch."""
    if os.path.exists(path):
        os.remove(path)


def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Basic dimension tables
    cur.execute(
        """
        CREATE TABLE segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Fact table that stores numeric metric values per (segment, year)
    cur.execute(
        """
        CREATE TABLE financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            value_millions REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (metric_id) REFERENCES metrics(id),
            UNIQUE(segment_id, metric_id, fiscal_year)
        );
        """
    )

    # A completely irrelevant table that exists purely to increase the search space
    cur.execute(
        """
        CREATE TABLE contract_awards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            award_year INTEGER NOT NULL,
            contract_name TEXT NOT NULL,
            award_value_billion REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        );
        """
    )

    conn.commit()


def _populate_dimensions(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert segments
    cur.executemany(
        "INSERT INTO segments (name) VALUES (?);",
        [(s,) for s in SEGMENTS],
    )

    # Insert metric names
    cur.executemany(
        "INSERT INTO metrics (name) VALUES (?);",
        [(m,) for m in METRICS],
    )

    conn.commit()


def _get_id(cur: sqlite3.Cursor, table: str, name: str) -> int:
    cur.execute(f"SELECT id FROM {table} WHERE name = ?", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Entry '{name}' not found in table '{table}'.")
    return int(row[0])


def _populate_financials(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper caches for IDs
    segment_ids = {name: _get_id(cur, "segments", name) for name in SEGMENTS}
    metric_ids = {name: _get_id(cur, "metrics", name) for name in METRICS}

    rows = []

    # Insert the ground-truth operating income numbers for Technical Solutions
    for year, value in TECH_SOLUTIONS_OI:
        rows.append(
            (
                segment_ids["Technical Solutions"],
                metric_ids["operating_income"],
                year,
                value,
            )
        )

    # Populate distracting data: random numbers for other metrics / segments / years
    for segment in SEGMENTS:
        for metric in METRICS:
            # We skip the already-inserted true rows to avoid duplicates
            if segment == "Technical Solutions" and metric == "operating_income":
                continue

            for year in range(2015, 2021):
                # Random noise between 100 and 12,000 (millions) just to clutter the DB
                random_value = round(random.uniform(100.0, 12000.0), 1)
                rows.append(
                    (
                        segment_ids[segment],
                        metric_ids[metric],
                        year,
                        random_value,
                    )
                )

    cur.executemany(
        """
        INSERT INTO financials (segment_id, metric_id, fiscal_year, value_millions)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )

    conn.commit()


def _populate_contract_awards(conn: sqlite3.Connection):
    cur = conn.cursor()
    segment_ids = {name: _get_id(cur, "segments", name) for name in SEGMENTS}

    fake_contracts = [
        "DDG-51 Destroyer",
        "LPD-29 Amphibious Ship",
        "CVN-80 Enterprise",
        "CVN-81 Unnamed",
        "LHA-8 Bougainville",
        "NSC-10 Unnamed",
        "NSC-11 Unnamed",
    ]

    rows = []
    for _ in range(50):
        seg = random.choice(SEGMENTS)
        year = random.randint(2015, 2020)
        contract = random.choice(fake_contracts)
        value = round(random.uniform(0.2, 5.0), 2)  # in billions
        rows.append((segment_ids[seg], year, contract, value))

    cur.executemany(
        """
        INSERT INTO contract_awards (segment_id, award_year, contract_name, award_value_billion)
        VALUES (?, ?, ?, ?);
        """,
        rows,
    )

    conn.commit()


# ----------------------------- Public entry-point -----------------------------

def create_augmented_db(db_path: str):
    _ensure_fresh_db(db_path)

    conn = sqlite3.connect(db_path)

    _create_schema(conn)
    _populate_dimensions(conn)
    _populate_financials(conn)
    _populate_contract_awards(conn)

    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
