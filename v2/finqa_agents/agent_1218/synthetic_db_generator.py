import argparse
import sqlite3
from pathlib import Path

# Data we will seed into the database.  Only the data required to answer the question is added
# at this baseline stage.  The augmented generator will enrich this schema later.
SEED_DATA = [
    # metric_name, year, value (in millions USD where applicable, matching the source table)
    ("operating cash flow", 2015, 4898.0),
    ("operating cash flow", 2016, 1500.0),
    ("operating cash flow", 2017, 2909.0),
    ("total debt",          2015, 13032.0),
    ("total debt",          2016, 10154.0),
    ("total debt",          2017, 10406.0),
]

def create_db(path: str):
    # Ensure parent folders exist
    Path(path).parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(path) as conn:
        cur = conn.cursor()

        # Drop table if it already exists to guarantee idempotency.
        cur.execute("DROP TABLE IF EXISTS financial_metrics")

        # Very small schema for the baseline environment.
        cur.execute(
            """
            CREATE TABLE financial_metrics (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                metric_name  TEXT    NOT NULL,
                year         INTEGER NOT NULL,
                value        REAL    NOT NULL
            )
            """
        )

        cur.executemany(
            "INSERT INTO financial_metrics (metric_name, year, value) VALUES (?,?,?)",
            SEED_DATA,
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate a synthetic finance sqlite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be stored.",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
