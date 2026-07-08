import argparse
import sqlite3
import os

# -----------------------------------------------------------------------------
# Synthetic database generator (basic version)
# -----------------------------------------------------------------------------
# The goal of this generator is to create just enough structured information so
# that the correct plan (which will be written later) can retrieve the
# quantities that are required to calculate the answer to the question:
#     "What was the ratio of the average loan and lease receivables to the
#      automobile origination volume (for 2003)?"
#
# We therefore model a very small financial-metrics warehouse.  For realism we
# will include several metrics – not only the two that matter – so that an
# agent will still have to identify the correct ones.  The schema is kept
# simple for now; it will be made more elaborate in the augmented version.
# -----------------------------------------------------------------------------

DEFAULT_DB_NAME = "synthetic_finance.db"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS yearly_metrics (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    year    INTEGER NOT NULL,
    metric  TEXT    NOT NULL,
    value   REAL    NOT NULL
);
"""

# Minimal set of rows required + a few distractors
ROWS = [
    # year, metric, value
    (2003, "loan and lease receivables",          43.2),
    (2003, "average loan and lease receivables",  41.7),
    (2003, "automobile origination volume",       27.8),
    (2003, "automobile market share",              6.1),
    (2003, "30+ day delinquency rate",             1.46),
    (2003, "net charge-off ratio",                 0.41),
    (2003, "overhead ratio",                      35.0),
    # Add a couple of 2002 rows so that year filtering matters.
    (2002, "average loan and lease receivables",  31.7),
    (2002, "automobile origination volume",       25.3),
]


def build_database(output_path: str):
    # Remove old DB if it exists so that reruns start cleanly
    if os.path.exists(output_path):
        os.remove(output_path)

    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    # Create schema
    cur.executescript(SCHEMA_SQL)

    # Insert data
    cur.executemany(
        "INSERT INTO yearly_metrics (year, metric, value) VALUES (?, ?, ?);",
        ROWS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB.")
    parser.add_argument("--output", default=DEFAULT_DB_NAME, help="Path to output SQLite file.")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
