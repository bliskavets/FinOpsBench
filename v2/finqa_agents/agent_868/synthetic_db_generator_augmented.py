import argparse
import os
import random
import sqlite3
from typing import Dict, List

# ---------------------------------------------------------------------------
# Synthetic data definitions
# ---------------------------------------------------------------------------

# Core years that matter for the question (keep the canonical numbers)
MAIN_COMPONENT_DATA: Dict[int, Dict[str, float]] = {
    # year: {component_type: fair_value (in millions)}
    2013: {
        "service_only": 2.5,
        "internal_performance": 3.5,
        "market": 3.0,  # 2.5 + 3.5 + 3.0 = 9.0
    },
    2014: {
        "service_only": 4.0,
        "internal_performance": 4.0,
        "market": 3.0,  # 4.0 + 4.0 + 3.0 = 11.0
    },
    2015: {
        "service_only": 4.0,
        "internal_performance": 4.5,
        "market": 3.5,  # 4.0 + 4.5 + 3.5 = 12.0
    },
}

# Additional decoy years to make the environment noisier.
DECOY_YEARS: List[int] = [2011, 2012, 2016]
COMPONENT_TYPES: List[str] = [
    "service_only",
    "internal_performance",
    "market",
]

# ---------------------------------------------------------------------------
# SQLite schema helpers
# ---------------------------------------------------------------------------

SCHEMA_STATEMENTS = [
    # Fine-grained component table.
    """
    CREATE TABLE IF NOT EXISTS rsu_vested_fair_value_components (
        year INTEGER NOT NULL,
        component_type TEXT NOT NULL,
        fair_value REAL NOT NULL,
        PRIMARY KEY (year, component_type)
    )
    """,
    # Metadata for component types (mostly flavour, but adds an extra join path).
    """
    CREATE TABLE IF NOT EXISTS component_type_metadata (
        component_type TEXT PRIMARY KEY,
        description TEXT
    )
    """,
    # Optional summary table that may — or may not — hold totals for quick access.
    """
    CREATE TABLE IF NOT EXISTS rsu_vested_fair_values_summary (
        year INTEGER PRIMARY KEY,
        total_fair_value REAL NOT NULL
    )
    """,
]

# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

def _populate_component_metadata(cur: sqlite3.Cursor):
    """Insert readable descriptions for each component type."""
    rows = [
        ("service_only", "RSUs that vest solely based on a service period"),
        (
            "internal_performance",
            "RSUs that vest upon achievement of internal performance metrics",
        ),
        ("market", "RSUs with vesting linked to external (market) hurdles"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO component_type_metadata (component_type, description) VALUES (?, ?)",
        rows,
    )


def _populate_component_data(cur: sqlite3.Cursor):
    """Populate the granular component table with both core and decoy years."""

    # Insert the key data for 2013–2015 exactly as required.
    for year, components in MAIN_COMPONENT_DATA.items():
        for ctype, value in components.items():
            cur.execute(
                "INSERT OR REPLACE INTO rsu_vested_fair_value_components (year, component_type, fair_value) VALUES (?, ?, ?)",
                (year, ctype, value),
            )

    # Produce plausible—but irrelevant—decoy data for other years.
    random.seed(42)  # deterministic so CI runs stay stable.
    for year in DECOY_YEARS:
        for ctype in COMPONENT_TYPES:
            # Random value between 2.0 and 6.0
            value = round(random.uniform(2.0, 6.0), 2)
            cur.execute(
                "INSERT OR REPLACE INTO rsu_vested_fair_value_components (year, component_type, fair_value) VALUES (?, ?, ?)",
                (year, ctype, value),
            )


def _populate_summary_table(cur: sqlite3.Cursor):
    """Fill the summary table. For extra complexity, omit totals for 2013-2014 forcing agents to recompute."""

    # Calculate totals for every year present in the component table.
    cur.execute(
        """
        SELECT year, SUM(fair_value) as total
        FROM rsu_vested_fair_value_components
        GROUP BY year
        """
    )
    all_totals = cur.fetchall()  # List[Tuple[int, float]]

    # Decide which totals to insert directly: we will deliberately skip 2013 and 2014.
    years_to_skip = {2013, 2014}
    for year, total in all_totals:
        if year in years_to_skip:
            continue  # leave these two years absent so the path is longer
        cur.execute(
            "INSERT OR REPLACE INTO rsu_vested_fair_values_summary (year, total_fair_value) VALUES (?, ?)",
            (year, total),
        )


# ---------------------------------------------------------------------------
# Main build function
# ---------------------------------------------------------------------------

def build_database(output_path: str):
    """Create and populate the augmented synthetic database."""
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    conn = sqlite3.connect(output_path)
    try:
        cur = conn.cursor()
        # Create schema
        for stmt in SCHEMA_STATEMENTS:
            cur.execute(stmt)

        # Populate data
        _populate_component_metadata(cur)
        _populate_component_data(cur)
        _populate_summary_table(cur)

        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite DB with distractors."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
