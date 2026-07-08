import argparse
import sqlite3
from pathlib import Path

def build_schema(conn: sqlite3.Connection):
    """Create the minimal schema needed to solve the task.

    The question requires three numeric figures:
      1. 2009 net revenue
      2. 2010 net revenue
      3. Retail-electric-price variance (the contribution of pricing changes)

    A single table that stores metric ↦ amount (in millions) is sufficient for
    this basic version of the environment.  Additional complexity will be added
    in the augmented generator later.
    """
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS net_revenue_analysis (
            metric TEXT PRIMARY KEY,
            amount REAL NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the concrete synthetic values that match the scenario."""
    rows = [
        ("2009_net_revenue", 4694.0),
        ("2010_net_revenue", 5051.0),
        ("retail_electric_price_variance", 137.0),
        # The following rows are not strictly required by the solver but mimic
        # the original table and will be useful in the augmented version.
        ("volume_weather", 231.0),
        ("provision_for_regulatory_proceedings", 26.0),
        ("rough_production_cost_equalization", 19.0),
        ("ano_decommissioning_trust", -24.0),
        ("fuel_recovery", -44.0),
        ("other", 12.0),
    ]

    conn.executemany(
        "INSERT OR REPLACE INTO net_revenue_analysis (metric, amount) VALUES (?, ?);",
        rows,
    )
    conn.commit()


def main(output_path: str):
    # Ensure the directory exists.
    db_path = Path(output_path)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        build_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created.",
    )
    args = parser.parse_args()

    main(args.output)
