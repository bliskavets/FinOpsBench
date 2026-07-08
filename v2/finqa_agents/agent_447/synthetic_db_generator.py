import argparse
import sqlite3
from pathlib import Path

"""
This generator builds the minimal SQLite schema needed to answer the question:
"What was the percent of avg exposure on the 2017 derivative receivables?"

The required numeric inputs are:
  • three-year average exposure for 2017 (in billions)
  • derivative receivables, net of all collateral, for 2017 (in billions)

They are stored in a single table `derivative_metrics` so that higher-level
helper tools can retrieve them and perform the percentage calculation.
"""

def build_db(path: Path):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Re-create table for idempotency when generator is re-run
    cur.execute("DROP TABLE IF EXISTS derivative_metrics")
    cur.execute(
        """
        CREATE TABLE derivative_metrics (
            year INTEGER PRIMARY KEY,
            avg_exposure_billion REAL NOT NULL,
            derivative_receivables_billion REAL NOT NULL
        )
        """
    )

    # Populate with the two years explicitly mentioned in the scenario
    rows = [
        (2016, 31.1, 41.4),  # Data for context / potential distractor
        (2017, 29.0, 40.4),  # Data needed to answer the question
    ]
    cur.executemany(
        "INSERT INTO derivative_metrics VALUES (?, ?, ?)", rows
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite file will be written.",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    # Ensure the parent directory exists, if any
    if output_path.parent.exists() is False:
        output_path.parent.mkdir(parents=True, exist_ok=True)

    build_db(output_path)


if __name__ == "__main__":
    main()