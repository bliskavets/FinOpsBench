import argparse
import sqlite3
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS capital_ratios (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    fiscal_year   INTEGER NOT NULL,
    ratio_type    TEXT    NOT NULL,
    ratio_value   REAL    NOT NULL,
    UNIQUE (fiscal_year, ratio_type)
);
"""

# Minimal set of rows needed to answer the question.
SEED_ROWS = [
    # fiscal_year, ratio_type, ratio_value
    (2008, "tier_1_capital", 11.92),
    (2009, "tier_1_capital", 11.67),
    # The following rows are not strictly necessary for the answer but
    # make the table look a bit more realistic.
    (2008, "tier_1_common", 2.30),
    (2009, "tier_1_common", 9.60),
    (2008, "total_capital", 15.70),
    (2009, "total_capital", 15.25),
    (2008, "leverage", 6.08),
    (2009, "leverage", 6.89),
]


def generate_database(db_path: Path) -> None:
    """Create the SQLite database and populate it with synthetic data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.executescript(SCHEMA)

    # Populate table
    cur.executemany(
        "INSERT OR IGNORE INTO capital_ratios (fiscal_year, ratio_type, ratio_value) VALUES (?, ?, ?);",
        SEED_ROWS,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    # Ensure parent directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    generate_database(output_path)
