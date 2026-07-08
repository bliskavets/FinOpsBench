import argparse
import sqlite3
from pathlib import Path
from random import randint, uniform, choice


# ---------------------------------------------------------------------------
# Helper functions for fake / decoy data generation
# ---------------------------------------------------------------------------

def _random_financial_value(low: float = 10.0, high: float = 500.0) -> float:
    """Return a random float rounded to 1 decimal place to mimic a metric."""
    return round(uniform(low, high), 1)


def _populate_irrelevant_metrics(cur, year_ids, metric_id):
    """Insert random values into year_metric_values for *other* metrics."""
    for yid in year_ids:
        # Skip the real DSO metric_id that will be populated deterministically
        for _ in range(randint(2, 4)):
            fake_metric_id = choice([m for m in range(100, 120) if m != metric_id])
            cur.execute(
                "INSERT OR REPLACE INTO year_metric_values (year_id, metric_id, value) VALUES (?, ?, ?);",
                (yid, fake_metric_id, _random_financial_value()),
            )


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def create_augmented_finance_db(db_path: str):
    """Create a *richer* SQLite database that stores various company metrics
    across fiscal years.  The schema is intentionally split into multiple
    tables to force multi-hop reasoning for an agent.
    """
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS years (
            year_id     INTEGER PRIMARY KEY,
            fiscal_year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS metrics (
            metric_id   INTEGER PRIMARY KEY,
            metric_name TEXT UNIQUE NOT NULL
        );

        /* Junction table holding the actual values. */
        CREATE TABLE IF NOT EXISTS year_metric_values (
            year_id   INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value     REAL    NOT NULL,
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY (year_id)   REFERENCES years(year_id),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate deterministic data necessary for the task
    # ------------------------------------------------------------------
    # 1. Insert years (add some extra to create noise)
    years_to_insert = [2004, 2005, 2006, 2007]
    cur.executemany(
        "INSERT OR IGNORE INTO years (fiscal_year) VALUES (?);",
        [(y,) for y in years_to_insert],
    )

    # Retrieve year_ids for later use
    cur.execute("SELECT year_id, fiscal_year FROM years;")
    mapping_yearid = {fy: yid for yid, fy in cur.fetchall()}

    # 2. Insert metrics (include extra decoy metrics)
    core_metrics = [
        (1, "Days Sales Outstanding"),
        (2, "Accounts Receivable, net"),
        (3, "Revenue"),
    ]
    # Add some bogus metric names as decoys
    decoy_metrics = [(mid, f"Decoy Metric {mid}") for mid in range(100, 120)]
    cur.executemany(
        "INSERT OR IGNORE INTO metrics (metric_id, metric_name) VALUES (?, ?);",
        core_metrics + decoy_metrics,
    )

    # 3. Insert TRUE DSO values for 2005 & 2006
    dso_metric_id = 1  # by construction above
    values = [
        (mapping_yearid[2005], dso_metric_id, 36),
        (mapping_yearid[2006], dso_metric_id, 39),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO year_metric_values (year_id, metric_id, value) VALUES (?, ?, ?);",
        values,
    )

    # 4. Fill irrelevant metrics for noise
    _populate_irrelevant_metrics(cur, list(mapping_yearid.values()), dso_metric_id)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic_finance.db with richer, multi-table schema."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_finance_db(args.output)


if __name__ == "__main__":
    main()
