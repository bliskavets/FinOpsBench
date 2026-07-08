import argparse
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

_RANDOM = random.Random(42)  # global seed for reproducibility


def _random_date(start_year: int = 2005, end_year: int = 2022):
    """Return a random ISO‐formatted date between *start_year* and *end_year*."""
    start_dt = datetime(start_year, 1, 1)
    end_dt = datetime(end_year, 12, 31)
    delta = end_dt - start_dt
    return (start_dt + timedelta(days=_RANDOM.randint(0, delta.days))).date().isoformat()


# ---------------------------------------------------------------------------
# Database creation logic
# ---------------------------------------------------------------------------


def create_augmented_database(db_path: Path):
    """Create a richer SQLite database modelling multiple acquisitions.

    The schema is purposely more granular than the minimal variant:
      • Table `acquisitions` captures one record per acquisition.
      • Table `acquisition_components` stores the monetary breakdown of the
        purchase price (one row per component).  The total purchase price must
        therefore be reconstructed via aggregation, adding a layer of
        indirection that increases the reasoning complexity.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Schema definition
    # ------------------------------------------------------------------

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS acquisitions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            target_name     TEXT NOT NULL,
            acquisition_date TEXT NOT NULL,
            reporting_segment TEXT  -- optional textual data
        );

        CREATE TABLE IF NOT EXISTS acquisition_components (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id  INTEGER NOT NULL,
            component_name  TEXT NOT NULL,
            amount_thousands REAL NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Insert the *relevant* acquisition – Sentinelle Medical
    # ------------------------------------------------------------------

    cur.execute(
        """
        INSERT INTO acquisitions (target_name, acquisition_date, reporting_segment)
        VALUES (?, ?, ?);
        """,
        (
            "Sentinelle Medical",  # target
            "2010-08-09",          # fictitious close date
            "Breast Health",
        ),
    )
    sentinelle_id = cur.lastrowid

    # Component breakdown (all values in thousands)
    sentinelle_components = [
        (sentinelle_id, "Cash Payment", 84751),
        (sentinelle_id, "Contingent Consideration", 29500),
        # Extra, irrelevant components – these *do not* belong to purchase price
        (sentinelle_id, "Transaction Costs (expensed)", 1200),
        (sentinelle_id, "Equity Awards", 0),
    ]

    cur.executemany(
        """
        INSERT INTO acquisition_components (acquisition_id, component_name, amount_thousands)
        VALUES (?, ?, ?);
        """,
        sentinelle_components,
    )

    # ------------------------------------------------------------------
    # 3. Insert *distractor* acquisitions with noisy data
    # ------------------------------------------------------------------

    distractor_targets = [
        "AlphaTech Systems",
        "Beta Pharmaceuticals",
        "Gamma Analytics",
        "Delta Robotics",
        "Epsilon Renewable Energy",
    ]

    component_templates = [
        ("Cash Payment", lambda: _RANDOM.randint(20000, 150000)),
        ("Contingent Consideration", lambda: _RANDOM.randint(0, 50000)),
        ("Assumed Liabilities", lambda: _RANDOM.randint(1000, 10000)),
        ("Deferred Tax Benefit", lambda: _RANDOM.randint(500, 8000)),
    ]

    for tgt in distractor_targets:
        cur.execute(
            "INSERT INTO acquisitions (target_name, acquisition_date, reporting_segment) VALUES (?, ?, ?);",
            (
                tgt,
                _random_date(),
                _RANDOM.choice(["Diagnostics", "Surgical", "Breast Health", "Skeletal Health"]),
            ),
        )
        acq_id = cur.lastrowid

        # Each distractor acquisition will have all component types to appear realistic
        rows = [
            (acq_id, name, func()) for name, func in component_templates
        ]
        cur.executemany(
            "INSERT INTO acquisition_components (acquisition_id, component_name, amount_thousands) VALUES (?, ?, ?);",
            rows,
        )

    # ------------------------------------------------------------------
    # 4. Finalise
    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point CLI
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # ensure a fresh build each time

    create_augmented_database(db_path)


if __name__ == "__main__":
    main()
