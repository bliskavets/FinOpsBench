import argparse
import os
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

"""
Augmented synthetic database generator for the diversification-benefit scenario.
--------------------------------------------------------------------------
Compared with the "simple" version, this generator creates a richer schema
and additional (distracting) data.  Crucially, the figures that allow an
agent to compute the change between 2010 and 2009 are still present but are
hidden behind an extra indirection layer (`calculation_run` ➜
`diversification_benefit`).  Only the *final* calculation run for each year
contains the valid value; preliminary and archived runs are decoys.
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create (or open) the SQLite database at *db_path*."""
    return sqlite3.connect(db_path)


def initialize_schema(conn: sqlite3.Connection):
    """Create all tables required for the augmented environment."""
    cur = conn.cursor()

    # Meta-information about a single VaR calculation batch for a given year.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS calculation_run (
            run_id      INTEGER PRIMARY KEY,
            year        INTEGER NOT NULL,
            version     TEXT    NOT NULL,   -- e.g. 'prelim', 'final', 'archived'
            status      TEXT    NOT NULL,   -- e.g. 'completed', 'failed'
            created_at  TEXT    NOT NULL
        );
        """
    )

    # Diversification benefit result *per* calculation run.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS diversification_benefit (
            run_id                     INTEGER PRIMARY KEY,
            benefit_million            REAL    NOT NULL,
            FOREIGN KEY (run_id) REFERENCES calculation_run (run_id)
        );
        """
    )

    # Additional misleading table: breakdown of components (not needed).
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS var_component_breakdown (
            run_id      INTEGER,
            component   TEXT,
            value_million REAL,
            FOREIGN KEY (run_id) REFERENCES calculation_run (run_id)
        );
        """
    )

    conn.commit()


def _insert_run(cur, year: int, version: str, status: str, run_dt: datetime) -> int:
    """Helper to insert a row into `calculation_run` and return the run_id."""
    cur.execute(
        """INSERT INTO calculation_run (year, version, status, created_at)
               VALUES (?, ?, ?, ?);""",
        (year, version, status, run_dt.isoformat()),
    )
    return cur.lastrowid


def populate_core_data(conn: sqlite3.Connection):
    """Insert the *correct* diversification benefit values for 2009 & 2010.

    For each of these years we create *two* runs:
        1. A misleading preliminary run (value slightly off).
        2. The authoritative final run (value exactly as in the scenario).
    """
    cur = conn.cursor()

    base_dt = datetime(2011, 1, 1)

    # Year 2009 ----------------------------------------------------------------
    prelim_2009 = _insert_run(cur, 2009, "prelim", "completed", base_dt - timedelta(days=500))
    final_2009  = _insert_run(cur, 2009, "final",  "completed", base_dt - timedelta(days=400))

    cur.executemany(
        "INSERT INTO diversification_benefit (run_id, benefit_million) VALUES (?, ?);",
        [
            (prelim_2009, 83.0),  # decoy value
            (final_2009,  82.0),  # correct value
        ],
    )

    # Year 2010 ----------------------------------------------------------------
    prelim_2010 = _insert_run(cur, 2010, "prelim", "completed", base_dt - timedelta(days=200))
    final_2010  = _insert_run(cur, 2010, "final",  "completed", base_dt - timedelta(days=100))

    cur.executemany(
        "INSERT INTO diversification_benefit (run_id, benefit_million) VALUES (?, ?);",
        [
            (prelim_2010, 60.0),  # decoy value
            (final_2010,  59.0),  # correct value
        ],
    )

    conn.commit()


def populate_additional_noise(conn: sqlite3.Connection):
    """Add extra years, failed runs, and component breakdown noise."""
    cur = conn.cursor()

    base_dt = datetime(2012, 1, 1)
    random.seed(42)

    for year in (2008, 2011, 2012):
        # Create 1-3 runs per year to create clutter.
        for version in ["prelim", "archived", "final"]:
            run_id = _insert_run(cur, year, version, random.choice(["completed", "failed"]), base_dt)

            # The diversification benefit figure is random noise for these years
            benefit = round(random.uniform(50, 90), 1)
            cur.execute(
                "INSERT INTO diversification_benefit (run_id, benefit_million) VALUES (?, ?);",
                (run_id, benefit),
            )

            # Insert component breakdown rows (entirely irrelevant for the task)
            for component in ("IB", "CIO", "Mortgage", "Treasury"):
                val = round(benefit * random.uniform(0.15, 0.35), 1)
                cur.execute(
                    "INSERT INTO var_component_breakdown (run_id, component, value_million) VALUES (?, ?, ?);",
                    (run_id, component, val),
                )

    conn.commit()

###############################################################################
# Main entry-point                                                            #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (hard mode).")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent != Path(""):
        os.makedirs(db_path.parent, exist_ok=True)

    # (Re)create the database from scratch every time for determinism.
    if db_path.exists():
        db_path.unlink()

    conn = create_connection(str(db_path))
    try:
        initialize_schema(conn)
        populate_core_data(conn)
        populate_additional_noise(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
