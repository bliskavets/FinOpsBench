import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
This script builds a minimal SQLite database that contains just enough
information to compute the answer to the question: "What would 2007 free cash
flow have been without capital spending, in millions?"

Schema
------
statement_metrics(
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    year    INTEGER NOT NULL,
    metric  TEXT    NOT NULL,   -- e.g. "free_cash_flow", "capital_spending"
    value   REAL    NOT NULL    -- value in millions USD; capital spending is
                                -- stored as a *negative* number (cash outflow)
)

Only a handful of rows are inserted—enough to allow the downstream tools to
retrieve free‐cash‐flow and capital‐spending numbers for multiple years.  A few
additional, irrelevant metrics/years are inserted so the dataset is not
completely trivial.
"""

# ---------------------------------------------------------------------------
# Data to populate the database
# ---------------------------------------------------------------------------
ROWS = [
    # Core figures required to answer the question
    (2007, "free_cash_flow", 440.4),
    (2007, "capital_spending", -308.5),

    # Additional rows (noise / realism)
    (2006, "free_cash_flow", 183.1),
    (2006, "capital_spending", -279.6),
    (2005, "free_cash_flow", 267.1),
    (2005, "capital_spending", -291.7),
    (2007, "cash_from_ops", 673.0),
    (2006, "cash_from_ops", 401.4),
    (2005, "cash_from_ops", 558.8),
]

# ---------------------------------------------------------------------------
# Main build routine
# ---------------------------------------------------------------------------

def build_db(path: Path):
    # Ensure parent directory exists
    path.parent.mkdir(parents=True, exist_ok=True)

    # Connect (this will create the file)
    conn = sqlite3.connect(str(path))
    cur = conn.cursor()

    # Drop table if it already exists (idempotent behaviour)
    cur.execute("DROP TABLE IF EXISTS statement_metrics")

    # Create schema
    cur.execute(
        """
        CREATE TABLE statement_metrics (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER NOT NULL,
            metric  TEXT    NOT NULL,
            value   REAL    NOT NULL
        )
        """
    )

    # Insert data
    cur.executemany(
        "INSERT INTO statement_metrics (year, metric, value) VALUES (?, ?, ?)",
        ROWS,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic_finance.db for the Ball Corp scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to the SQLite file to create.")
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
