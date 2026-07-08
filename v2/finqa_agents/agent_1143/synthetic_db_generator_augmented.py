import argparse
import sqlite3
from pathlib import Path
import random

"""
synthetic_db_generator_augmented.py
-----------------------------------
This is the *augmented* version of the synthetic–finance database generator.  It
creates a richer / noisier schema than the minimal one used in the vanilla
environment.  The true signal that is required to answer the question is still
present but it is now buried inside a more realistic data-model containing
additional tables, columns and irrelevant rows.

High-level rationale for the augmented schema
--------------------------------------------
1.  Dimensional modelling:  A separate `metrics` dimension table is introduced
    to catalogue a wide variety of financial indicators (only one of which is
    actually necessary for the task:  `REMARKETING_SUPPORT`).

2.  Fact table with composite (metric_code, year) primary key:  The amounts are
    moved into `yearly_metric_values`, forcing a join with `metrics` to
    interpret rows correctly.

3.  Noise:  
    • Dozens of extra metrics and additional years (2010-2015) are populated
      with random looking data to distract an agent that simply enumerates all
      values.  None of these distractors are useful for computing the final
      answer.
    • Two more tables – `regions` and `company_regions` – are added even though
      they are irrelevant for the task.  Tooling that will be provided later
      will not expose them, but they increase schema complexity so that an
      agent attempting raw SQL exploration is more likely to wander off.

The *ground-truth* amounts needed for the answer remain identical to the basic
scenario:
    2012-12-31  →  7.5  (billions)
    2013-12-31  →  6.6  (billions)
"""

# ---------------------------------------------------------------------------
# Helper data for populating random / noisy rows
# ---------------------------------------------------------------------------
RANDOM_METRICS = {
    "CAPITAL_RATIO": ("Tier-1 capital ratio", "percent"),
    "STANDBY_LOC": ("Outstanding standby letters of credit", "billions"),
    "TOTAL_ASSETS": ("Total consolidated assets", "billions"),
    "NPA_RATIO": ("Non-performing assets ratio", "percent"),
    "LOAN_GROWTH": ("Annualised loan growth", "percent"),
}

YEARS = list(range(2010, 2016))  # 2010 … 2015 inclusive


# ---------------------------------------------------------------------------
# Core generator logic
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()  # ensure a clean build

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Enable foreign-key enforcement (disabled by default in SQLite).
        cur.execute("PRAGMA foreign_keys = ON;")

        # ------------------------------------------------------------------
        # Schema definitions
        # ------------------------------------------------------------------
        cur.executescript(
            """
            CREATE TABLE metrics (
                metric_code   TEXT PRIMARY KEY,
                description   TEXT NOT NULL,
                unit          TEXT NOT NULL
            );

            CREATE TABLE yearly_metric_values (
                metric_code   TEXT NOT NULL REFERENCES metrics(metric_code),
                year          INTEGER NOT NULL,
                value         REAL    NOT NULL,
                PRIMARY KEY (metric_code, year)
            );

            -- Irrelevant dimension tables (noise)
            CREATE TABLE regions (
                region_id     INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT NOT NULL
            );

            CREATE TABLE company_regions (
                company_id    INTEGER,
                region_id     INTEGER,
                PRIMARY KEY (company_id, region_id)
            );
            """
        )

        # ------------------------------------------------------------------
        # Populate the metrics table (ground-truth + noise)
        # ------------------------------------------------------------------
        ground_truth_metric = ("REMARKETING_SUPPORT", "Dollar amount supporting remarketing programmes", "billions")
        cur.execute("INSERT INTO metrics (metric_code, description, unit) VALUES (?, ?, ?);", ground_truth_metric)

        for code, (desc, unit) in RANDOM_METRICS.items():
            cur.execute("INSERT INTO metrics (metric_code, description, unit) VALUES (?, ?, ?);", (code, desc, unit))

        # ------------------------------------------------------------------
        # Populate yearly_metric_values
        # ------------------------------------------------------------------
        # 1) Ground-truth rows
        cur.executemany(
            "INSERT INTO yearly_metric_values (metric_code, year, value) VALUES (?, ?, ?);",
            [
                ("REMARKETING_SUPPORT", 2012, 7.5),
                ("REMARKETING_SUPPORT", 2013, 6.6),
            ],
        )

        # 2) Noise rows for other metrics / other years
        def random_val(unit: str) -> float:
            if unit == "billions":
                return round(random.uniform(1.0, 50.0), 1)
            elif unit == "percent":
                return round(random.uniform(0.5, 20.0), 2)
            else:
                return round(random.random() * 1000, 2)

        for code, (_, unit) in RANDOM_METRICS.items():
            for yr in YEARS:
                value = random_val(unit)
                cur.execute(
                    "INSERT INTO yearly_metric_values (metric_code, year, value) VALUES (?, ?, ?);",
                    (code, yr, value),
                )

        # 3) Noise rows for the ground-truth metric but *other* years
        for yr in (2010, 2011, 2014, 2015):
            cur.execute(
                "INSERT INTO yearly_metric_values (metric_code, year, value) VALUES (?, ?, ?);",
                ("REMARKETING_SUPPORT", yr, round(random.uniform(5.0, 9.0), 1)),
            )

        # ------------------------------------------------------------------
        # Populate noisy region tables (not used by tools)
        # ------------------------------------------------------------------
        sample_regions = ["Mid-Atlantic", "South-East", "Mid-West", "Pacific", "New England"]
        cur.executemany("INSERT INTO regions (name) VALUES (?);", [(r,) for r in sample_regions])

        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite database file.",
    )
    args = parser.parse_args()

    create_augmented_db(Path(args.output))
    print(f"Augmented database created at {args.output}")


if __name__ == "__main__":
    main()
