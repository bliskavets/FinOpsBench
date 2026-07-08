import argparse
import os
import sqlite3
from pathlib import Path
import random


# ------------------------------ Helper functions ------------------------------

def reset_db(path: str):
    """Delete any existing database at `path` so every run is deterministic."""
    p = Path(path)
    if p.exists():
        p.unlink()


def exec_many(cur: sqlite3.Cursor, sql: str, rows):
    """Convenience wrapper around executemany with commit."""
    cur.executemany(sql, rows)


# --------------------------- Main DB construction -----------------------------

def create_augmented_db(db_path: str):
    """Build a richer synthetic finance DB that still contains the facts
    required to compute the 2018 ratio, but is cluttered with additional,
    potentially distracting, information and more normalized schema.
    """
    reset_db(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Core dimension tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE years (
            year_id INTEGER PRIMARY KEY,
            calendar_year INTEGER UNIQUE
        );

        CREATE TABLE scenario_types (
            scenario_type_id INTEGER PRIMARY KEY,
            driver TEXT NOT NULL,               -- e.g. 'interest_rate', 'fx'
            magnitude_pct INTEGER NOT NULL,     -- e.g. 10, 5, etc.
            direction TEXT NOT NULL             -- 'increase' or 'decrease'
        );
        """
    )

    # ------------------------------------------------------------------
    # Fact tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE interest_rate_impacts (
            impact_id INTEGER PRIMARY KEY,
            year_id     INTEGER NOT NULL,
            scenario_type_id INTEGER NOT NULL,
            impact_musd REAL NOT NULL,               -- impact in millions USD
            FOREIGN KEY(year_id) REFERENCES years(year_id),
            FOREIGN KEY(scenario_type_id) REFERENCES scenario_types(scenario_type_id)
        );

        CREATE TABLE interest_rate_metadata (
            year_id INTEGER PRIMARY KEY,
            fixed_rate_pct REAL,
            variable_rate_pct REAL,
            narrative TEXT,
            FOREIGN KEY(year_id) REFERENCES years(year_id)
        );

        /* A completely unrelated (noise) table */
        CREATE TABLE derivative_positions (
            position_id INTEGER PRIMARY KEY,
            year_id INTEGER NOT NULL,
            derivative_type TEXT NOT NULL,
            notional_musd REAL,
            is_open INTEGER DEFAULT 1,
            FOREIGN KEY(year_id) REFERENCES years(year_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables
    # ------------------------------------------------------------------
    years = [(1, 2016), (2, 2017), (3, 2018), (4, 2019)]
    exec_many(cur, "INSERT INTO years (year_id, calendar_year) VALUES (?, ?);", years)

    scenario_types = [
        (1, "interest_rate", 10, "increase"),
        (2, "interest_rate", 10, "decrease"),
        (3, "interest_rate", 5, "increase"),   # decoy
        (4, "interest_rate", 5, "decrease"),   # decoy
        (5, "fx", 10, "strengthen"),            # unrelated driver
        (6, "fx", 10, "weaken"),                # unrelated driver
    ]
    exec_many(cur, "INSERT INTO scenario_types VALUES (?, ?, ?, ?);", scenario_types)

    # ------------------------------------------------------------------
    # Populate fact tables – include true impacts + several irrelevant ones.
    # ------------------------------------------------------------------
    # True impacts for 10% interest-rate shock (increase / decrease)
    true_impacts = [
        # 2018 (year_id=3)
        (None, 3, 1, -91.3),  # 10% increase
        (None, 3, 2,  82.5),  # 10% decrease
        # 2017 (year_id=2)
        (None, 2, 1, -20.2),
        (None, 2, 2,  20.6),
    ]

    # Add some decoy impacts (5% shocks + FX shocks) with random numbers
    random.seed(42)
    decoy_impacts = []
    for year_id in (1, 2, 3, 4):
        for scenario_type_id in (3, 4, 5, 6):
            decoy_val = round(random.uniform(-50, 50), 1)
            decoy_impacts.append((None, year_id, scenario_type_id, decoy_val))

    exec_many(cur,
              "INSERT INTO interest_rate_impacts VALUES (?, ?, ?, ?);",
              true_impacts + decoy_impacts)

    # Metadata table
    metadata_rows = [
        (1, 0.75, 0.25, "Lorem ipsum 2016"),
        (2, 0.94, 0.06, "Lorem ipsum 2017"),
        (3, 0.86, 0.14, "Lorem ipsum 2018"),
        (4, 0.80, 0.20, "Lorem ipsum 2019"),
    ]
    exec_many(cur, "INSERT INTO interest_rate_metadata VALUES (?, ?, ?, ?);", metadata_rows)

    # Derivative positions (noise)
    derivatives = [
        (None, 3, "interest_rate_swap", 0.0, 0),  # closed position 2018
        (None, 2, "interest_rate_swap", 300.0, 1),
        (None, 4, "fx_forward", 150.0, 1),
    ]
    exec_many(cur, "INSERT INTO derivative_positions VALUES (?, ?, ?, ?, ?);", derivatives)

    conn.commit()
    conn.close()


# ---------------------------------- CLI ---------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite DB.",
    )
    args = parser.parse_args()
    create_augmented_db(args.output)


if __name__ == "__main__":
    main()