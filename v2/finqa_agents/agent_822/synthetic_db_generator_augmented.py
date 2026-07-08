import argparse
import os
import random
import sqlite3
from typing import List, Tuple

# -------------  Helper functions to generate synthetic data -------------

def random_million(min_val: int = 10_000, max_val: int = 600_000) -> int:
    """Return a random integer representing a USD amount in millions."""
    return random.randint(min_val, max_val)


def add_entities(cursor: sqlite3.Cursor, entities: List[str]) -> None:
    cursor.executemany(
        "INSERT INTO entities (entity_name) VALUES (?);",
        [(e,) for e in entities],
    )


def add_metrics(cursor: sqlite3.Cursor, metrics: List[Tuple[str, str]]) -> None:
    """Insert metrics.

    Each tuple is (metric_name, description).
    """
    cursor.executemany(
        "INSERT INTO metrics (metric_name, description) VALUES (?, ?);",
        metrics,
    )


def add_measurement(
    cursor: sqlite3.Cursor,
    entity_id: int,
    metric_id: int,
    year: int,
    value: int,
):
    cursor.execute(
        """
        INSERT INTO measurements (entity_id, metric_id, year, value_millions)
        VALUES (?, ?, ?, ?);
        """,
        (entity_id, metric_id, year, value),
    )


# --------------------------  Main generator  ---------------------------

def create_augmented_database(db_path: str):
    # Make the generation deterministic for reproducibility
    random.seed(42)

    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema: split information across three tables to increase hops.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE entities (
            entity_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            metric_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name  TEXT NOT NULL,
            description  TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE measurements (
            entity_id      INTEGER NOT NULL,
            metric_id      INTEGER NOT NULL,
            year           INTEGER NOT NULL,
            value_millions INTEGER NOT NULL,
            PRIMARY KEY (entity_id, metric_id, year),
            FOREIGN KEY (entity_id) REFERENCES entities(entity_id),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert entities (we add extra ones as distractors)
    # ------------------------------------------------------------------
    entities = [
        "Group Inc.",  # The one we need
        "GS Bank USA",
        "GS&Co. Broker Dealer",
        "International Subsidiary A",
        "Retail Banking Arm"
    ]
    add_entities(cur, entities)

    # Map entity names to ids for convenience
    cur.execute("SELECT entity_id, entity_name FROM entities;")
    entity_map = {name: eid for eid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert metrics (again, many irrelevant ones)
    # ------------------------------------------------------------------
    metrics = [
        ("risk_weighted_assets", "Basel I risk-weighted asset amounts"),
        ("tier1_capital", "Tier 1 regulatory capital"),
        ("tier2_capital", "Tier 2 regulatory capital"),
        ("total_capital", "Total regulatory capital"),
        ("liquidity_coverage_ratio", "Liquidity coverage ratio (%)"),
        ("net_stable_funding_ratio", "Net stable funding ratio (%)")
    ]
    add_metrics(cur, metrics)

    # Map metric names to ids
    cur.execute("SELECT metric_id, metric_name FROM metrics;")
    metric_map = {name: mid for mid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert measurements. Add a lot of noise rows plus the key rows.
    # ------------------------------------------------------------------
    years = [2009, 2010, 2011, 2012, 2013]

    # For each entity & metric, generate random values for all years
    # EXCEPT: we will overwrite the exact rows for
    # Group Inc. + risk_weighted_assets for 2011 and 2012 with the true values.
    for entity in entities:
        for metric in metric_map.keys():
            for yr in years:
                # Temporary placeholder value (will overwrite if it's a key row)
                value = random_million()
                add_measurement(cur, entity_map[entity], metric_map[metric], yr, value)

    # Overwrite (or upsert) the true values for the target rows.
    # We will use INSERT OR REPLACE to ensure the primary-key row gets updated.
    true_rows = [
        (entity_map["Group Inc."], metric_map["risk_weighted_assets"], 2012, 399_928),
        (entity_map["Group Inc."], metric_map["risk_weighted_assets"], 2011, 457_027),
    ]
    for row in true_rows:
        cur.execute(
            """
            INSERT OR REPLACE INTO measurements (entity_id, metric_id, year, value_millions)
            VALUES (?, ?, ?, ?);
            """,
            row,
        )

    conn.commit()
    conn.close()


# -----------------------------  CLI entry  -----------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database with distractor data.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
