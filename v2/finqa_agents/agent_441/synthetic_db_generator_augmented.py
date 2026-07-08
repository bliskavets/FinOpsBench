import argparse
import sqlite3
from pathlib import Path
import random
import string

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a *richer* SQLite database than the one produced in the basic
version.  The purpose of this augmented DB is to make the information
needed to answer the question available, but buried inside a slightly
more realistic & noisy schema.

Schema (high-level) --------------------------------------------------
1. metrics
      metric_id   INTEGER  PRIMARY KEY
      name        TEXT     UNIQUE                -- canonical name

2. metric_aliases  (aliases introduce another indirection layer)
      alias       TEXT     PRIMARY KEY
      metric_id   INTEGER  REFERENCES metrics(metric_id)

3. yearly_metric_amounts                                -- wide table
      metric_id   INTEGER   REFERENCES metrics(metric_id)
      year        INTEGER
      amount_mil INTEGER
      PRIMARY KEY (metric_id, year)

4. asset_classes  (completely irrelevant for the answer, distraction)
      asset_id    INTEGER PRIMARY KEY
      asset_name  TEXT UNIQUE

5. securitization_summary   (also distraction)
      asset_id    INTEGER   REFERENCES asset_classes(asset_id)
      year        INTEGER
      amount_mil INTEGER
      PRIMARY KEY (asset_id, year)

The *only* rows required for the answer are the three records in
`yearly_metric_amounts` for the metric named "cash_flows_on_retained_interests".
Everything else is fluff.
"""

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def random_alias(base: str) -> str:
    """Create a pseudo-random alias by mangling the base name slightly."""
    salt = "".join(random.choices(string.ascii_lowercase, k=3))
    pick = random.choice([
        lambda s: s.replace("_", ""),
        lambda s: s.replace("_", " "),
        lambda s: s.upper(),
        lambda s: s.capitalize(),
    ])
    return f"{pick(base)}_{salt}"

# ---------------------------------------------------------------------------
# Schema & population functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            metric_id INTEGER PRIMARY KEY,
            name      TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_aliases (
            alias      TEXT PRIMARY KEY,
            metric_id  INTEGER NOT NULL,
            FOREIGN KEY(metric_id) REFERENCES metrics(metric_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS yearly_metric_amounts (
            metric_id   INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            amount_mil  INTEGER NOT NULL,
            PRIMARY KEY (metric_id, year),
            FOREIGN KEY(metric_id) REFERENCES metrics(metric_id)
        )
        """
    )

    # Additional noisy tables ------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_classes (
            asset_id   INTEGER PRIMARY KEY,
            asset_name TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS securitization_summary (
            asset_id   INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            amount_mil INTEGER NOT NULL,
            PRIMARY KEY (asset_id, year),
            FOREIGN KEY(asset_id) REFERENCES asset_classes(asset_id)
        )
        """
    )

    conn.commit()


def populate_metrics(conn: sqlite3.Connection):
    """Insert both relevant and irrelevant metrics."""
    relevant_metric = "cash_flows_on_retained_interests"
    distractor_metrics = [
        "cash_flow_operations",
        "cash_flows_from_financing",
        "total_assets_securitized",
        "net_revenue_underwriting",
        "loan_loss_reserve",
    ]

    cur = conn.cursor()

    # Insert canonical metric names
    all_metrics = [relevant_metric] + distractor_metrics
    for name in all_metrics:
        cur.execute("INSERT OR IGNORE INTO metrics(name) VALUES (?)", (name,))

    # Generate aliases for additional indirection
    cur.execute("SELECT metric_id, name FROM metrics")
    for metric_id, name in cur.fetchall():
        # create between 1 and 3 aliases for each metric
        for _ in range(random.randint(1, 3)):
            alias = random_alias(name)
            cur.execute(
                "INSERT OR IGNORE INTO metric_aliases(alias, metric_id) VALUES (?, ?)",
                (alias, metric_id),
            )

    conn.commit()


def populate_yearly_amounts(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Get IDs
    cur.execute("SELECT metric_id, name FROM metrics")
    metric_map = {name: m_id for m_id, name in cur.fetchall()}

    # Data relevant to the question -----------------------------------------
    cash_flow_data = [
        (2013, 249),
        (2012, 389),
        (2011, 569),
    ]
    for year, amt in cash_flow_data:
        cur.execute(
            "INSERT OR REPLACE INTO yearly_metric_amounts(metric_id, year, amount_mil) VALUES (?,?,?)",
            (metric_map["cash_flows_on_retained_interests"], year, amt),
        )

    # Insert noisy, irrelevant yearly data for every other metric ------------
    for metric_name in metric_map:
        if metric_name == "cash_flows_on_retained_interests":
            continue  # already done
        for year in (2011, 2012, 2013, 2014):
            fake_amount = random.randint(50, 60000)
            cur.execute(
                "INSERT OR REPLACE INTO yearly_metric_amounts(metric_id, year, amount_mil) VALUES (?,?,?)",
                (metric_map[metric_name], year, fake_amount),
            )

    conn.commit()


def populate_asset_class_noise(conn: sqlite3.Connection):
    """Pure distraction tables with semi-random data."""
    assets = [
        "residential_mortgages",
        "commercial_mortgages",
        "auto_loans",
        "credit_card_receivables",
        "student_loans",
    ]
    cur = conn.cursor()
    for asset in assets:
        cur.execute("INSERT OR IGNORE INTO asset_classes(asset_name) VALUES (?)", (asset,))

    cur.execute("SELECT asset_id FROM asset_classes")
    asset_ids = [row[0] for row in cur.fetchall()]
    for asset_id in asset_ids:
        for year in range(2010, 2015):
            cur.execute(
                "INSERT OR REPLACE INTO securitization_summary(asset_id, year, amount_mil) VALUES (?,?,?)",
                (asset_id, year, random.randint(100, 90000)),
            )
    conn.commit()

# ---------------------------------------------------------------------------
# Main driver
# ---------------------------------------------------------------------------

def build_database(output_path: str):
    Path(output_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(output_path) as conn:
        create_schema(conn)
        populate_metrics(conn)
        populate_yearly_amounts(conn)
        populate_asset_class_noise(conn)
    print(f"Augmented synthetic finance DB created at {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB with extra complexity.")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    build_database(args.output)