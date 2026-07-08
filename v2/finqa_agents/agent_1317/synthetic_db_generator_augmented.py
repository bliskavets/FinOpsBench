import argparse
import os
import sqlite3
from datetime import date, timedelta

"""
Augmented synthetic database generator.

The goal of this augmented version is to model a slightly richer financial
warehouse so that an autonomous agent must navigate a multi-table, multi-row
schema (and potentially distracting information) to answer the target
question:

    "Unrecognized prior service cost is what percent of prepaid pension cost
    as of December 31 1998?"

Database layout (SQLite):

    metrics_dim
    ------------
    metric_id    INTEGER PRIMARY KEY
    metric_name  TEXT UNIQUE NOT NULL
        A dimension table storing the textual description of each pension-
        related metric (e.g., "unrecognized prior service cost").

    metric_values
    -------------
    metric_id    INTEGER  -- FK → metrics_dim(metric_id)
    as_of_date   TEXT     -- ISO date string YYYY-MM-DD
    value        REAL     -- numeric amount in thousands of dollars

        Composite PK on (metric_id, as_of_date) guarantees single snapshot per
        metric per date.

The generator writes the SQLite file supplied via --output (default
"synthetic_finance.db").  If the file already exists it is **re-created** to
keep runs idempotent.

Besides the two metrics actually needed for the answer, a variety of other
metrics and dates are inserted as distractors to make tool-based reasoning
harder.
"""

# ----------------------------------------------------------------------------
# Helper utilities
# ----------------------------------------------------------------------------

def _recreate_db(path: str) -> sqlite3.Connection:
    """Remove any existing DB file and create an empty one, returning the connection."""
    if os.path.exists(path):
        os.remove(path)
    return sqlite3.connect(path)


def _insert_core_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE metrics_dim (
            metric_id   INTEGER PRIMARY KEY,
            metric_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE metric_values (
            metric_id  INTEGER NOT NULL,
            as_of_date TEXT    NOT NULL,
            value      REAL    NOT NULL,
            PRIMARY KEY (metric_id, as_of_date),
            FOREIGN KEY (metric_id) REFERENCES metrics_dim(metric_id)
        );
        """
    )


def _seed_data(cur: sqlite3.Cursor):
    """Populate the dimension and fact tables with both relevant and distractor data."""
    # ------------------------------------------------------------------
    # Dimension rows (metric_id is auto-assigned in insertion order)
    # ------------------------------------------------------------------
    metric_names = [
        "unrecognized prior service cost",     # needed — id will be 1
        "prepaid pension cost",                # needed — id will be 2
        "unrecognized net gain",
        "vested benefit obligation",
        "accumulated benefit obligation",
        "projected benefit obligation",
        "plan assets at fair value",
        "expected long-term rate of return",
        "discount rate assumption",
    ]
    cur.executemany("INSERT INTO metrics_dim (metric_name) VALUES (?);",
                    [(name,) for name in metric_names])

    # Utility mapping: name → id
    cur.execute("SELECT metric_id, metric_name FROM metrics_dim;")
    name_to_id = {name: mid for mid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Fact rows with several dates per metric (1997-12-31 .. 1999-12-31)
    # Only the value for 1998-12-31 is ultimately required for the answer.
    # ------------------------------------------------------------------
    rows = []  # (metric_id, as_of_date, value)

    # Relevant metric 1 – unrecognized prior service cost (in thousands)
    rows.extend([
        (name_to_id["unrecognized prior service cost"], "1997-12-31", 12500.0),
        (name_to_id["unrecognized prior service cost"], "1998-12-31", 13455.0),  # <-- required
        (name_to_id["unrecognized prior service cost"], "1999-12-31", 12000.0),
    ])

    # Relevant metric 2 – prepaid pension cost (in thousands)
    rows.extend([
        (name_to_id["prepaid pension cost"], "1997-12-31", 25500.0),
        (name_to_id["prepaid pension cost"], "1998-12-31", 35603.0),  # <-- required
        (name_to_id["prepaid pension cost"], "1999-12-31", 31000.0),
    ])

    # Distractor metrics with assorted dates/values
    from random import randint, uniform

    def random_value(base):
        return round(base * uniform(0.8, 1.2), 2)

    date_list = ["1997-12-31", "1998-12-31", "1999-12-31"]

    for metric in (
        "unrecognized net gain",
        "vested benefit obligation",
        "accumulated benefit obligation",
        "projected benefit obligation",
        "plan assets at fair value",
        "expected long-term rate of return",
        "discount rate assumption",
    ):
        mid = name_to_id[metric]
        base = randint(10000, 200000)
        for d in date_list:
            rows.append((mid, d, random_value(base)))

    cur.executemany(
        "INSERT INTO metric_values (metric_id, as_of_date, value) VALUES (?, ?, ?);",
        rows,
    )


# ----------------------------------------------------------------------------
# Entry point
# ----------------------------------------------------------------------------

def create_augmented_db(output_path: str = "synthetic_finance.db"):
    """Generate the augmented SQLite database at the specified location."""
    conn = _recreate_db(output_path)
    cur = conn.cursor()

    _insert_core_schema(cur)
    _seed_data(cur)

    conn.commit()
    conn.close()
    print(f"Augmented synthetic DB created at: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination SQLite file (will be overwritten if exists)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
