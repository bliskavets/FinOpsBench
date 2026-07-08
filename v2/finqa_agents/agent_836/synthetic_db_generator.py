import argparse
import sqlite3
from pathlib import Path

# -------------------------
# Synthetic DB Generator
# -------------------------
# This script creates the minimal SQLite database required for answering the
# question: "what is the variation observed in the risk-free interest rate during
# 2015 and 2016?"  
#
# The only necessary information is the risk-free interest rate for 2015 and
# 2016. We nevertheless also add the 2014 figure to make the table look more
# realistic, although it is not needed for the computation.
#
# Table created:
#   risk_free_rates(year INTEGER PRIMARY KEY, rate REAL) – rate is expressed in
#   percentage points (e.g. 1.07 represents 1.07%).
# -----------------------------------------------------------------------------

def create_database(db_path: Path):
    """Create the SQLite database and populate it with synthetic data."""

    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()

        # Drop table if it already exists (allow re-runs)
        cursor.execute("DROP TABLE IF EXISTS risk_free_rates")

        # Create table
        cursor.execute(
            """
            CREATE TABLE risk_free_rates (
                year INTEGER PRIMARY KEY,
                rate REAL NOT NULL -- Stored as e.g. 1.15 meaning 1.15%
            )
            """
        )

        # Insert the synthetic data extracted from the scenario
        data = [
            (2014, 1.18),
            (2015, 1.07),
            (2016, 1.15),
        ]
        cursor.executemany(
            "INSERT INTO risk_free_rates (year, rate) VALUES (?, ?)", data
        )
        conn.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate synthetic finance database for risk-free interest rates"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_database(db_path)
    print(f"Synthetic database created at {db_path.absolute()}")


if __name__ == "__main__":
    main()
