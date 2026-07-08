import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Synthetic data definitions – only a subset is relevant to the final answer
# ---------------------------------------------------------------------------
# Core rows that *matter* for the task
CORE_YEARS: List[int] = [2014, 2015, 2016, 2017]
CORE_PRICE_CAPS: List[Tuple[int, float]] = [
    (2014, 822),
    (2015, 388),
    (2016, 423),
    (2017, 534),  # 2017 provided in scenario
]
CORE_AVG_SPOT_RATES: List[Tuple[int, float]] = [
    (2014, 689),
    (2015, 287),
    (2016, 94),
    # 2017 deliberately left NULL / missing
]

# Distractor (noise) years that are *not* referenced by the question
NOISE_YEARS = list(range(2010, 2014)) + list(range(2018, 2023))

def _random_price_cap() -> float:
    """Generate a random realistic-looking spot-price cap."""
    return round(random.uniform(350, 900), 2)

def _random_avg_rate() -> float:
    """Generate a random realistic-looking average spot rate."""
    return round(random.uniform(50, 750), 2)

# ---------------------------------------------------------------------------
# Database creation helpers
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor):
    """Create all tables needed for the augmented environment."""
    cur.execute(
        """
        CREATE TABLE years (
            id   INTEGER PRIMARY KEY,   -- actual calendar year
            note TEXT                  -- free-form description / distraction
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE price_caps (
            year_id INTEGER REFERENCES years(id),
            spot_price_cap REAL,
            UNIQUE(year_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE average_spot_rates (
            year_id INTEGER REFERENCES years(id),
            average_rate REAL,
            UNIQUE(year_id)
        );
        """
    )

    # An extra table that is irrelevant for the current question but adds
    # complexity – each record links a year to a fictitious hydrology index.
    cur.execute(
        """
        CREATE TABLE hydrology_conditions (
            year_id INTEGER REFERENCES years(id),
            subsystem TEXT,
            hydro_index REAL
        );
        """
    )


def _populate_years(cur: sqlite3.Cursor):
    """Insert both core and noise years into the *years* master table."""
    all_years = CORE_YEARS + NOISE_YEARS
    for y in all_years:
        cur.execute(
            "INSERT INTO years (id, note) VALUES (?, ?);",
            (y, f"Calendar year {y}"),
        )


def _populate_price_caps(cur: sqlite3.Cursor):
    # First the core rows (truthful)
    for year, cap in CORE_PRICE_CAPS:
        cur.execute(
            "INSERT INTO price_caps (year_id, spot_price_cap) VALUES (?, ?);",
            (year, cap),
        )

    # Then noise rows
    for year in NOISE_YEARS:
        cur.execute(
            "INSERT OR IGNORE INTO price_caps (year_id, spot_price_cap) VALUES (?, ?);",
            (year, _random_price_cap()),
        )


def _populate_avg_rates(cur: sqlite3.Cursor):
    for year, rate in CORE_AVG_SPOT_RATES:
        cur.execute(
            "INSERT INTO average_spot_rates (year_id, average_rate) VALUES (?, ?);",
            (year, rate),
        )

    for year in NOISE_YEARS + [2017]:  # explicitly add 2017 with NULL later
        if year in {y for y, _ in CORE_AVG_SPOT_RATES}:
            continue  # already inserted
        # 30% of noise rows will have NULL to mimic missing data situations
        if random.random() < 0.3:
            rate = None
        else:
            rate = _random_avg_rate()
        cur.execute(
            "INSERT OR IGNORE INTO average_spot_rates (year_id, average_rate) VALUES (?, ?);",
            (year, rate),
        )


def _populate_hydrology(cur: sqlite3.Cursor):
    subsystems = ["Southeast", "South", "Northeast", "North"]
    for year in CORE_YEARS + NOISE_YEARS:
        for subsystem in subsystems:
            cur.execute(
                "INSERT INTO hydrology_conditions (year_id, subsystem, hydro_index) VALUES (?, ?, ?);",
                (year, subsystem, round(random.uniform(0.4, 1.6), 2)),
            )

# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: Path):
    """Generate the augmented SQLite database with extra tables and noise."""

    if db_path.exists():
        db_path.unlink()  # ensure a clean slate

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_years(cur)
    _populate_price_caps(cur)
    _populate_avg_rates(cur)
    _populate_hydrology(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination SQLite file for the augmented synthetic DB",
    )
    args = parser.parse_args()

    create_augmented_database(Path(args.output))


if __name__ == "__main__":
    main()
