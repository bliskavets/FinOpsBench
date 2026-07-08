import argparse
import sqlite3
from pathlib import Path
import random

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* generator builds a richer and deliberately more convoluted
schema than the minimal version created in step-2.  The goal is to increase
reasoning complexity for any downstream agent while *still* keeping the true
answer reachable (through several hops).

Schema overview
===============
1. years
   id   INTEGER  PK AUTOINCREMENT
   year INTEGER  UNIQUE

2. tax_metrics
   id          INTEGER PK AUTOINCREMENT
   code        TEXT    UNIQUE      -- e.g. "state_local_after_federal"
   description TEXT

3. tax_data
   year_id   INTEGER  FK → years(id)
   metric_id INTEGER  FK → tax_metrics(id)
   value     REAL     -- stored as the *percentage* value (e.g. 3.0 means 3%)
   PRIMARY KEY (year_id, metric_id)

4. healthcare_trend_rates
   id             INTEGER PK AUTOINCREMENT
   old_rate       REAL    -- percentage
   new_rate       REAL
   effective_year INTEGER  FK → years(year)
   is_active      INTEGER  -- 1 = currently-adopted change *relevant to the task*

5. random_factoids   (decoy table to increase noise – not used for the answer)
   id   INTEGER PK AUTOINCREMENT
   fact TEXT

Key design choices
------------------
•  The target information (the three yearly percentages + the single pair of
   healthcare trend rates) is hidden inside larger tables among unrelated
   rows.
•  The healthcare trend table purposefully contains *multiple* historical
   changes but only one row is flagged `is_active = 1`.
•  Extra years (1999-2005) and extra tax metrics are filled with random data
   to mislead naive querying strategies.
"""

# ---------------------------------------------------------------------------
# Data constants (truthful values required to compute the final answer)
# ---------------------------------------------------------------------------
TARGET_YEARS = [2001, 2002, 2003]
STATE_LOCAL_VALUES = {
    2001: 3.0,
    2002: 3.9,
    2003: 2.2,
}
HEALTHCARE_TREND_ACTIVE = (7.5, 10.0, 2003)  # (old, new, effective_year)

# ---------------------------------------------------------------------------
# Helper – random but deterministic extra data (so repeated runs are stable)
# ---------------------------------------------------------------------------
_RANDOM_SEED = 42
random.seed(_RANDOM_SEED)

EXTRA_YEARS = [1999, 2000, 2004, 2005]
ALL_YEARS = sorted(set(TARGET_YEARS + EXTRA_YEARS))

EXTRA_TAX_METRICS = {
    "statutory_tax_rate": "Headline statutory corporate tax rate",
    "foreign_operations_effects": "Effect of foreign operations on tax rate",
    "other_federal_effects": "Misc. other federal tax effects",
    "inventories_adjustment": "IMV reserve adjustment (decoy)",
}

DECIMAL_RANGE = (
    0.0,
    40.0,
)  # plausible percentage bounds for decoy data


# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop any existing tables so multiple runs are idempotent.
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;
        DROP TABLE IF EXISTS random_factoids;
        DROP TABLE IF EXISTS healthcare_trend_rates;
        DROP TABLE IF EXISTS tax_data;
        DROP TABLE IF EXISTS tax_metrics;
        DROP TABLE IF EXISTS years;
        """
    )

    # ---------------------------------------------------------------------
    # Create tables
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE tax_metrics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT NOT NULL UNIQUE,
            description TEXT
        );

        CREATE TABLE tax_data (
            year_id   INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value     REAL    NOT NULL,
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY (year_id)   REFERENCES years(id)   ON DELETE CASCADE,
            FOREIGN KEY (metric_id) REFERENCES tax_metrics(id) ON DELETE CASCADE
        );

        CREATE TABLE healthcare_trend_rates (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            old_rate       REAL NOT NULL,
            new_rate       REAL NOT NULL,
            effective_year INTEGER NOT NULL,
            is_active      INTEGER DEFAULT 0,
            FOREIGN KEY (effective_year) REFERENCES years(year)
        );

        CREATE TABLE random_factoids (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            fact TEXT
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate years
    # ---------------------------------------------------------------------
    for yr in ALL_YEARS:
        cur.execute("INSERT INTO years (year) VALUES (?);", (yr,))

    # Convenience mapping year→id
    year_id_map = {
        yr: cur.execute("SELECT id FROM years WHERE year = ?;", (yr,)).fetchone()[0]
        for yr in ALL_YEARS
    }

    # ---------------------------------------------------------------------
    # Populate tax_metrics
    # ---------------------------------------------------------------------
    cur.execute(
        "INSERT INTO tax_metrics (code, description) VALUES (?, ?);",
        ("state_local_after_federal", "State & local income taxes after federal effect"),
    )
    for code, desc in EXTRA_TAX_METRICS.items():
        cur.execute(
            "INSERT INTO tax_metrics (code, description) VALUES (?, ?);", (code, desc)
        )

    metric_id_map = {
        code: cur.execute("SELECT id FROM tax_metrics WHERE code = ?;", (code,)).fetchone()[0]
        for code in ["state_local_after_federal", *EXTRA_TAX_METRICS.keys()]
    }

    # ---------------------------------------------------------------------
    # Insert DATA rows – true values for the *target* metric
    # ---------------------------------------------------------------------
    for yr, pct in STATE_LOCAL_VALUES.items():
        cur.execute(
            "INSERT INTO tax_data (year_id, metric_id, value) VALUES (?, ?, ?);",
            (year_id_map[yr], metric_id_map["state_local_after_federal"], pct),
        )

    # Decoy: fill the same metric for *other* years with random numbers
    for yr in EXTRA_YEARS:
        pct = round(random.uniform(*DECIMAL_RANGE), 1)
        cur.execute(
            "INSERT OR IGNORE INTO tax_data (year_id, metric_id, value) VALUES (?, ?, ?);",
            (year_id_map[yr], metric_id_map["state_local_after_federal"], pct),
        )

    # Decoy: populate extra metrics for all years with random values
    for code in EXTRA_TAX_METRICS.keys():
        for yr in ALL_YEARS:
            pct = round(random.uniform(*DECIMAL_RANGE), 1)
            cur.execute(
                "INSERT INTO tax_data (year_id, metric_id, value) VALUES (?, ?, ?);",
                (year_id_map[yr], metric_id_map[code], pct),
            )

    # ---------------------------------------------------------------------
    # Insert HEALTH-CARE trend changes
    # ---------------------------------------------------------------------
    # The *active* change (used to solve the task)
    cur.execute(
        """
        INSERT INTO healthcare_trend_rates (old_rate, new_rate, effective_year, is_active)
        VALUES (?, ?, ?, 1);
        """,
        HEALTHCARE_TREND_ACTIVE,
    )

    # Additional, *inactive* historical changes (decoys)
    inactive_changes = [
        (6.0, 9.0, 2000),
        (8.0, 12.0, 2005),
    ]
    for old, new, eff_yr in inactive_changes:
        cur.execute(
            "INSERT INTO healthcare_trend_rates (old_rate, new_rate, effective_year, is_active) VALUES (?, ?, ?, 0);",
            (old, new, eff_yr),
        )

    # ---------------------------------------------------------------------
    # Random factoids – pure noise
    # ---------------------------------------------------------------------
    lorem = [
        "Deferred tax assets were re-evaluated for recoverability in 2004.",
        "Inventory valuation reserves reversed in 2001 boosted EBITDA by 2.1%.",
        "Company adopted FASB Statement No. 151 during Q3-2005.",
    ]
    for fact in lorem:
        cur.execute("INSERT INTO random_factoids (fact) VALUES (?);", (fact,))

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate the *augmented* synthetic finance SQLite DB."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination .db file path (will be overwritten if exists)",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    build_database(db_path)
    print(f"Augmented synthetic database created at: {db_path}")


if __name__ == "__main__":
    main()
