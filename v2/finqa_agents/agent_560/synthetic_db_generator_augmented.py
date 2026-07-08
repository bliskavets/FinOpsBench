import argparse
import os
import sqlite3
import random
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Synthetic augmented database generator
# -----------------------------------------------------------------------------
#  The generator below builds a richer schema than the minimal one used in the
#  earlier steps.  The goal is to introduce indirection (categories ➜ metrics ➜
#  yearly values) and additional, irrelevant data that can potentially distract
#  an autonomous agent, while still keeping the path to the correct answer
#  viable.
# -----------------------------------------------------------------------------

# ------------------------------
# Data to seed (truthful rows)
# ------------------------------
INTANGIBLE_NET_COMPONENTS: List[Tuple[str, str, List[Tuple[int, float]]]] = [
    # metric_code,            description,                                  [(year,value), ...]
    ("goodwill",              "Goodwill carrying amount",                   [(2007, 745.7), (2008, 1167.5)]),
    ("developed_prod_tech_net", "Developed product technology – net",        [(2007, 1604.9), (2008, 2688.8)]),
    ("other_intangibles_net", "Other intangibles – net",                   [(2007, 104.8),  (2008, 197.8)]),
]

# Additional *distractor* metrics.  Values are arbitrary and **not** required
# for answering the question.
DISTRACTOR_METRICS: List[Tuple[str, str, str]] = [
    ("developed_prod_tech_gross", "Developed product technology – gross",     "intangibles_2014_gross_components"),
    ("other_intangibles_gross",   "Other intangibles – gross",               "intangibles_2014_gross_components"),
    ("accounts_payable",          "Accounts payable",                        "liabilities"),
    ("short_term_debt",           "Short-term debt",                          "liabilities"),
]

# Years for which we will generate distractor numeric values
YEARS = [2006, 2007, 2008, 2009, 2010]


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    # Category lookup
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    # Catalog of individual metrics
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics_catalog (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_code   TEXT UNIQUE NOT NULL,
            description   TEXT,
            category_id   INTEGER,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );
        """
    )

    # Observed numeric values per year
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_yearly_values (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id  INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            value      REAL NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES metrics_catalog(id)
        );
        """
    )
    conn.commit()


def insert_categories(conn: sqlite3.Connection, names: List[str]) -> None:
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO categories (name) VALUES (?);",
        [(n,) for n in names],
    )
    conn.commit()


def get_category_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT id FROM categories WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Category '{name}' not found in DB (programming error)")
    return row[0]


def insert_metric(conn: sqlite3.Connection, metric_code: str, description: str, category_name: str) -> int:
    cur = conn.cursor()
    category_id = get_category_id(conn, category_name)
    cur.execute(
        "INSERT OR IGNORE INTO metrics_catalog (metric_code, description, category_id) VALUES (?, ?, ?);",
        (metric_code, description, category_id),
    )
    # fetch id (whether newly inserted or existing)
    cur.execute("SELECT id FROM metrics_catalog WHERE metric_code = ?;", (metric_code,))
    return cur.fetchone()[0]


def insert_yearly_values(conn: sqlite3.Connection, metric_id: int, data: List[Tuple[int, float]]) -> None:
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO metric_yearly_values (metric_id, year, value) VALUES (?, ?, ?);",
        [(metric_id, y, v) for y, v in data],
    )


def populate_truth_data(conn: sqlite3.Connection) -> None:
    """Insert the *essential* data—three components of total intangibles net."""
    for metric_code, desc, yearly_values in INTANGIBLE_NET_COMPONENTS:
        metric_id = insert_metric(conn, metric_code, desc, "intangibles_2014_net_components")
        insert_yearly_values(conn, metric_id, yearly_values)
    conn.commit()


def populate_distractors(conn: sqlite3.Connection) -> None:
    """Insert a lot of irrelevant data to make the environment noisy."""
    rng = random.Random(42)  # deterministic seed
    for metric_code, desc, cat_name in DISTRACTOR_METRICS:
        metric_id = insert_metric(conn, metric_code, desc, cat_name)
        # create random-ish values for multiple years (not tied to truth)
        base = rng.uniform(50, 5000)
        year_values = []
        for yr in YEARS:
            delta = rng.uniform(-0.2, 0.2)  # +/-20% variation
            year_values.append((yr, round(base * (1 + delta), 2)))
        insert_yearly_values(conn, metric_id, year_values)
    conn.commit()


def build_augmented_database(output_path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    conn = sqlite3.connect(output_path)
    try:
        create_schema(conn)
        # Insert categories first (both needed and irrelevant)
        insert_categories(
            conn,
            [
                "intangibles_2014_net_components",
                "intangibles_2014_gross_components",
                "liabilities",
            ],
        )
        populate_truth_data(conn)
        populate_distractors(conn)
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite database to create / overwrite",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)
    print(f"Augmented synthetic finance database created at: {args.output}")


if __name__ == "__main__":
    main()
