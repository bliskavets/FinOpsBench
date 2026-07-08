import argparse
import sqlite3
from pathlib import Path
import random
from datetime import datetime

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script creates a *richer* SQLite database than the minimal version that was
built in `synthetic_db_generator.py`.  The additional structure forces a future
agent (or a human) to take several indirections when retrieving the facts that
are essential to answer the task-specific question (the percent change in
average Daily Earnings-at-Risk from 2001 to 2002).

Key design choices that add complexity while keeping the ground-truth answer
reachable:

1.  Metric indirection – numeric values live in `dear_values`; the human-readable
    metric name (e.g. "average_dear") is stored only once in `metrics_catalog`.
2.  Unit indirection – numeric *raw* values are stored in *US Dollars*; the
    multiplier that converts them into millions is stored in the separate
    `units` table.
3.  Additional superfluous entities/tables – e.g. `risk_types`, `risk_values` –
    are introduced to distract a naïve traversal strategy.
4.  Extra rows for years/metrics that are irrelevant to the final computation
    further increase the search space.

Even with the added noise, the correct data remain accessible through a
straightforward JOIN chain:

    metrics_catalog  →  dear_values  →  units

The tools to be provided in *tools_augmented.py* will encapsulate that logic so
that the agent does not touch SQL directly.
"""


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _ensure_dir(path: str):
    """Create the parent directory for *path* if it does not yet exist."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)


def _random_dollar_amount(min_val: float = 1e6, max_val: float = 5e7) -> float:
    """Return a random float representing a dollar amount between *min_val* and
    *max_val*.  Purely used for populating distractor rows.
    """
    return round(random.uniform(min_val, max_val), 2)


# ---------------------------------------------------------------------------
# Core DB generation
# ---------------------------------------------------------------------------

def create_database(db_path: str = "synthetic_finance.db") -> None:
    """Create an augmented SQLite database containing several tables that model
    risk metrics for a fictitious energy-trading company.
    """

    _ensure_dir(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop old schema (if any) so that re-running the generator keeps things
    # idempotent.
    cur.executescript(
        """
        DROP TABLE IF EXISTS metrics_catalog;
        DROP TABLE IF EXISTS units;
        DROP TABLE IF EXISTS dear_values;
        DROP TABLE IF EXISTS risk_types;
        DROP TABLE IF EXISTS risk_values;
        """
    )

    # ------------------------------------------------------------------
    # Table: units – indirection layer for unit conversion
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE units (
            unit_id      INTEGER PRIMARY KEY,
            unit_code    TEXT UNIQUE NOT NULL,  -- e.g. 'USD', 'USD_MILLIONS'
            multiplier   REAL NOT NULL          -- multiply raw value by this
        );
        """
    )

    units_rows = [
        (1, "USD", 1.0),
        (2, "USD_MILLIONS", 1e-6),
        (3, "USD_THOUSANDS", 1e-3),
    ]
    cur.executemany("INSERT INTO units VALUES (?, ?, ?);", units_rows)

    # ------------------------------------------------------------------
    # Table: metrics_catalog – dictionary of metric names
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE metrics_catalog (
            metric_id      INTEGER PRIMARY KEY,
            metric_code    TEXT UNIQUE NOT NULL,   -- canonical name, e.g. 'average_dear'
            metric_desc    TEXT                    -- free-form description
        );
        """
    )

    metrics_rows = [
        (1, "average_dear", "Average Daily Earnings at Risk (DE@R)"),
        (2, "end_of_period_dear", "DE@R at end of fiscal period"),
        (3, "average_var", "Average Value at Risk (VaR)"),
        (4, "peak_exposure", "Peak trading exposure for the year"),
    ]
    cur.executemany("INSERT INTO metrics_catalog VALUES (?, ?, ?);", metrics_rows)

    # ------------------------------------------------------------------
    # Table: dear_values – fact table linking metric, year, unit and value
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE dear_values (
            metric_id   INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            unit_id     INTEGER NOT NULL,
            value_raw   REAL    NOT NULL,  -- stored in the unit specified by unit_id
            PRIMARY KEY (metric_id, fiscal_year),
            FOREIGN KEY (metric_id) REFERENCES metrics_catalog(metric_id),
            FOREIGN KEY (unit_id)   REFERENCES units(unit_id)
        );
        """
    )

    # Insert the *true* numbers required for the task.  They are stored in
    # *US Dollars* and therefore must be divided by 1e6 to convert to millions.
    task_rows = [
        # average_dear for 2001 and 2002 (values expressed in raw USD)
        (1, 2001, 1, 6_400_000.00),
        (1, 2002, 1, 10_800_000.00),
    ]

    # Add distracting but plausible data for other metrics / years.
    distractor_rows = []
    random.seed(42)  # deterministic noise so tests are repeatable
    years = [1999, 2000, 2001, 2002, 2003, 2004]
    for metric_id in (2, 3, 4):
        for yr in years:
            distractor_rows.append(
                (metric_id, yr, random.choice([1, 2, 3]), _random_dollar_amount())
            )

    # Combine and insert
    cur.executemany(
        "INSERT INTO dear_values VALUES (?, ?, ?, ?);",
        task_rows + distractor_rows,
    )

    # ------------------------------------------------------------------
    # Additional distraction tables – not used for the correct answer, but
    # included to widen the search space.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE risk_types (
            risk_type_id  INTEGER PRIMARY KEY,
            name          TEXT UNIQUE NOT NULL,
            description   TEXT
        );
        """
    )
    cur.execute(
        """INSERT INTO risk_types (name, description) VALUES
            ('market', 'Market risk related to commodity price movements'),
            ('credit', 'Counterparty credit risk'),
            ('operational', 'Operational risk events');"""
    )

    cur.execute(
        """
        CREATE TABLE risk_values (
            risk_type_id INTEGER,
            fiscal_year  INTEGER,
            scenario     TEXT,
            value_raw    REAL,
            unit_id      INTEGER,
            FOREIGN KEY (risk_type_id) REFERENCES risk_types(risk_type_id),
            FOREIGN KEY (unit_id)      REFERENCES units(unit_id)
        );
        """
    )

    # Some random dummy entries for risk_values
    dummy_risk_values = [
        (1, 2002, 'stress_up_10pct', 3_200_000, 1),
        (2, 2001, 'base_case', 1_500_000, 1),
        (3, 2003, 'worst_case', 9_900_000, 1),
    ]
    cur.executemany("INSERT INTO risk_values VALUES (?, ?, ?, ?, ?);", dummy_risk_values)

    # Finalise
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite DB with extra complexity."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
