"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates an *augmented* SQLite database that contains a richer schema and a
significantly larger amount of synthetic data compared with the initial
version.  The additional tables, rows and columns are designed to make the
reasoning path toward the final answer (the 2016 ratio "AAA/AAA–AA-/AA3" over
"A+/A1–A-/A3" for the *net-of-all-collateral* metric) longer and more
error-prone for models that do not plan well.

Schema
------
    rating_categories (
        id            INTEGER PRIMARY KEY,
        description   TEXT UNIQUE           -- e.g. "AAA/AAA to AA-/AA3"
    )

    exposure_metrics (
        id            INTEGER PRIMARY KEY,
        name          TEXT UNIQUE,          -- e.g. "net_all_collateral"
        description   TEXT
    )

    derivative_exposures (
        id                  INTEGER PRIMARY KEY,
        rating_category_id  INTEGER NOT NULL,
        metric_id           INTEGER NOT NULL,
        year                INTEGER NOT NULL,
        exposure_value      REAL    NOT NULL, -- stored in *millions* USD
        FOREIGN KEY (rating_category_id) REFERENCES rating_categories(id),
        FOREIGN KEY (metric_id)          REFERENCES exposure_metrics(id)
    )

Design choices for extra complexity
-----------------------------------
1. Several additional rating buckets (including a fictitious "NR/Not Rated")
   and a default bucket are present to distract.
2. Four different exposure *metrics* are stored.  Only one of them
   ("net_all_collateral") is relevant for the correct answer.
3. Data for multiple years (2014-2020) is stored so the agent must filter on
   the correct year.
4. Plausible but irrelevant values are inserted for other (year, metric)
   combinations to increase the search space.
"""

import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Static (hard-coded) synthetic data – realistic enough for the task
# ---------------------------------------------------------------------------

RATING_CATEGORIES = [
    (1, "AAA/AAA to AA-/AA3"),
    (2, "A+/A1 to A-/A3"),
    (3, "BBB+/Baa1 to BBB-/Baa3"),
    (4, "BB+/Ba1 to B-/B3"),
    (5, "CCC+/Caa1 and below"),
    (6, "D/Default"),
    (7, "NR/Not Rated"),  # Noise bucket
]

EXPOSURE_METRICS = [
    (1, "net_all_collateral", "Exposure net of all collateral (millions USD)"),
    (2, "gross",             "Gross replacement cost (millions USD)"),
    (3, "peak",              "Peak exposure metric (millions USD)"),
    (4, "avg",               "Average exposure metric (millions USD)"),
]

# Helper – quick look-ups so that we do not hard-code foreign keys later on
METRIC_ID = {name: idx for idx, name, _ in EXPOSURE_METRICS}

# ---------------------------------------------------------------------------
# Core exposures (the *ground-truth* rows needed to compute the correct answer)
# ---------------------------------------------------------------------------
CORE_EXPOSURES = [
    # rating_category_id, metric_name, year, exposure_value
    (1, "net_all_collateral", 2016, 11449.0),  # AAA bucket, 2016
    (2, "net_all_collateral", 2016,  8505.0),  # A bucket,   2016
]

# ---------------------------------------------------------------------------
# Additional synthetic exposures to create noise & realism
# ---------------------------------------------------------------------------

def make_noise_exposures() -> list[tuple[int, str, int, float]]:
    """Generate a set of irrelevant rows for various buckets/metrics/years."""
    noise = []

    import random
    random.seed(42)

    years = list(range(2014, 2021))
    for cat_id, _ in RATING_CATEGORIES:
        for year in years:
            for metric in ("net_all_collateral", "gross", "peak", "avg"):
                # Skip the two CORE_EXPOSURES that already have correct values
                if (cat_id, metric, year) in {
                    (1, "net_all_collateral", 2016),
                    (2, "net_all_collateral", 2016),
                }:
                    continue

                # Generate a pseudo-realistic value.
                base = random.uniform(700.0, 15000.0)

                # Make bigger categories (low credit risk) have on average
                # higher exposures.
                adjustment = (8 - cat_id) * random.uniform(0.8, 1.2)
                value = round(base * adjustment, 2)
                noise.append((cat_id, metric, year, value))
    return noise


# Combine everything
ALL_EXPOSURES = CORE_EXPOSURES + make_noise_exposures()

# ---------------------------------------------------------------------------
# DB builder implementation
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: str):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path.as_posix())
    cur = conn.cursor()

    # Drop tables if they already exist to keep the script idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS derivative_exposures;
        DROP TABLE IF EXISTS exposure_metrics;
        DROP TABLE IF EXISTS rating_categories;
        """
    )

    # Create tables
    cur.executescript(
        """
        CREATE TABLE rating_categories (
            id          INTEGER PRIMARY KEY,
            description TEXT UNIQUE NOT NULL
        );

        CREATE TABLE exposure_metrics (
            id          INTEGER PRIMARY KEY,
            name        TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE derivative_exposures (
            id                  INTEGER PRIMARY KEY,
            rating_category_id  INTEGER NOT NULL,
            metric_id           INTEGER NOT NULL,
            year                INTEGER NOT NULL,
            exposure_value      REAL    NOT NULL,
            FOREIGN KEY (rating_category_id) REFERENCES rating_categories(id),
            FOREIGN KEY (metric_id)          REFERENCES exposure_metrics(id)
        );
        """
    )

    # Populate reference tables
    cur.executemany(
        "INSERT INTO rating_categories (id, description) VALUES (?, ?)",
        RATING_CATEGORIES,
    )
    cur.executemany(
        "INSERT INTO exposure_metrics (id, name, description) VALUES (?, ?, ?)",
        EXPOSURE_METRICS,
    )

    # Prepare exposure rows with foreign keys resolved
    exposure_rows = [
        (
            None,  # auto-pk for derivative_exposures.id
            cat_id,
            METRIC_ID[metric_name],
            year,
            exposure_value,
        )
        for cat_id, metric_name, year, exposure_value in ALL_EXPOSURES
    ]

    cur.executemany(
        """
        INSERT INTO derivative_exposures (
            id, rating_category_id, metric_id, year, exposure_value
        ) VALUES (?, ?, ?, ?, ?)
        """,
        exposure_rows,
    )

    conn.commit()
    conn.close()

    print(f"Augmented synthetic database created at {db_path}")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate the *augmented* synthetic finance database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
