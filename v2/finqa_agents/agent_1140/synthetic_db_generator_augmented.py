import argparse
import sqlite3
import random
from typing import List, Tuple

"""
Augmented synthetic database generator for the finance scenario
--------------------------------------------------------------
This version intentionally introduces extra complexity compared to the minimal
`synthetic_db_generator.py` that exists in the base environment.

Key design choices that make the environment harder for an agent:
1.  Normalisation:  data is split across **four** tables (metrics, years,
    metric_aliases and metric_values).  The agent therefore needs multiple
    look-ups (metric alias ➜ metric_id, calendar year ➜ year_id, then the value).
2.  Noise data:   We add several **irrelevant metrics** plus values for a wider
    range of years (2015-2021).  Only a subset of the rows is required to
    compute the answer, everything else is distracting.
3.  Slight randomness:  Irrelevant metric values are randomly generated within
    a sensible range so that each run of the generator yields a *different* but
    equally plausible dataset, while the rows needed for the ground-truth
    calculation remain deterministic.

The ground-truth values for metric = "net pension cost" for the years 2017-2019
are fixed to 138, 137 and 135 (all in millions of USD).  Consequently the
correct answer (average) is still 136.7, exactly matching the original task.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Table of canonical metric names
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metrics (
            metric_id     INTEGER PRIMARY KEY,
            name          TEXT UNIQUE NOT NULL
        );
        """
    )

    # Table of alternative aliases that might be used in plain language questions
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_aliases (
            alias         TEXT PRIMARY KEY,
            metric_id     INTEGER NOT NULL,
            FOREIGN KEY(metric_id) REFERENCES metrics(metric_id)
        );
        """
    )

    # Table of distinct calendar years – kept separate to force an extra join
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS years (
            year_id       INTEGER PRIMARY KEY,
            calendar_year INTEGER UNIQUE NOT NULL
        );
        """
    )

    # Fact table: ( metric_id, year_id )  →  numeric value in millions
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS metric_values (
            metric_id     INTEGER NOT NULL,
            year_id       INTEGER NOT NULL,
            value         REAL NOT NULL,
            PRIMARY KEY (metric_id, year_id),
            FOREIGN KEY(metric_id) REFERENCES metrics(metric_id),
            FOREIGN KEY(year_id)   REFERENCES years(year_id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data population helpers
# ---------------------------------------------------------------------------

CORE_METRIC_NAME = "net pension cost"

OTHER_METRICS: List[str] = [
    "service cost",
    "interest cost",
    "expected return on plan assets",
    "amortisation of loss",
    "settlements",
    "administrative expenses",
]

# Pre-defined deterministic values for *net pension cost* so that the answer
# is always 136.7 when averaged over 2017-2019.
FIXED_PENSION_COST_VALUES = {
    2015: 140.0,
    2016: 139.0,
    2017: 138.0,
    2018: 137.0,
    2019: 135.0,
    2020: 130.0,
    2021: 128.0,
}

ALL_CALENDAR_YEARS: List[int] = list(range(2015, 2022))  # 2015–2021 inclusive


def _insert_metrics(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Insert the core metric first so that we know its ID is 1 (not strictly
    # needed, but convenient)
    all_metrics = [CORE_METRIC_NAME] + OTHER_METRICS
    cur.executemany(
        "INSERT OR IGNORE INTO metrics(name) VALUES (?)", ((m,) for m in all_metrics)
    )
    conn.commit()

    # Add a few alias spellings to make life interesting
    alias_mapping = {
        "net pension cost": CORE_METRIC_NAME,
        "net pension costs": CORE_METRIC_NAME,
        "average net pension cost": CORE_METRIC_NAME,  # deliberately vague
        "service costs": "service cost",
        "interest costs": "interest cost",
        "roi on pension assets": "expected return on plan assets",
        "pension settlements": "settlements",
    }

    # Resolve metric names → ids
    cur.execute("SELECT metric_id, name FROM metrics")
    name_to_id = {name: mid for (mid, name) in cur.fetchall()}

    cur.executemany(
        "INSERT OR IGNORE INTO metric_aliases(alias, metric_id) VALUES (?, ?)",
        ((alias, name_to_id[name]) for alias, name in alias_mapping.items()),
    )
    conn.commit()


def _insert_years(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO years(calendar_year) VALUES (?)",
        ((y,) for y in ALL_CALENDAR_YEARS),
    )
    conn.commit()


def _random_value(base: float, pct_variation: float = 0.15) -> float:
    """Return a random value around *base* within ±pct_variation%"""
    variation = base * pct_variation
    return round(random.uniform(base - variation, base + variation), 1)


def _insert_metric_values(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Fetch helper look-ups
    cur.execute("SELECT metric_id, name FROM metrics")
    metrics = cur.fetchall()  # type: List[Tuple[int, str]]
    name_to_id = {name: mid for (mid, name) in metrics}

    cur.execute("SELECT year_id, calendar_year FROM years")
    year_rows = cur.fetchall()
    year_to_id = {year: yid for (yid, year) in year_rows}

    # Insert deterministic values for the *net pension cost* metric
    pension_id = name_to_id[CORE_METRIC_NAME]
    deterministic_rows = [
        (pension_id, year_to_id[yr], val) for yr, val in FIXED_PENSION_COST_VALUES.items()
    ]

    cur.executemany(
        "INSERT OR REPLACE INTO metric_values(metric_id, year_id, value) VALUES (?, ?, ?)",
        deterministic_rows,
    )

    # Now insert *random* but plausible numbers for all the *other* metrics
    for mid, metric_name in metrics:
        if metric_name == CORE_METRIC_NAME:
            continue  # already done

        # Choose a base so that numbers look realistic (100 ± 15%)
        base_value = random.uniform(80.0, 120.0)
        random_rows = [
            (mid, year_to_id[yr], _random_value(base_value)) for yr in ALL_CALENDAR_YEARS
        ]
        cur.executemany(
            "INSERT OR REPLACE INTO metric_values(metric_id, year_id, value) VALUES (?, ?, ?)",
            random_rows,
        )

    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    # Use foreign key enforcement (disabled by default in SQLite)
    conn.execute("PRAGMA foreign_keys = ON;")

    _create_schema(conn)
    _insert_metrics(conn)
    _insert_years(conn)
    _insert_metric_values(conn)

    conn.close()
    print(f"Augmented synthetic database written to: {args.output}")


if __name__ == "__main__":
    main()
