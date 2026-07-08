import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator.py
------------------------
Creates a *minimal* SQLite database that contains exactly the facts required to
solve the benchmark question:
    "If risk-weighted assets held flat, how much (in millions) would Tier-1
    capital have to decline for the Tier-1 capital ratio to reach 8 %?"

The only information that is strictly necessary to answer this is:
  • Tier-1 capital for the reference period (Dec-2013) – although the
    *absolute* number is not needed for the final difference, we keep it for
    completeness; and
  • Risk-weighted assets (RWA) for the same period, because the 8 % threshold
    is applied to RWA.

We store those figures (in millions of USD) in a simple table called
`regulatory_metrics` with the schema:
    metric          TEXT    -- e.g. 'tier1_capital', 'risk_weighted_assets'
    year            INTEGER -- 2013, 2012, …
    value_millions  INTEGER -- numeric value **already expressed in millions**

The generator is deliberately kept minimal at this stage; the augmented version
later in the pipeline will expand on this structure and add noise / decoys.
"""

def build_db(path: Path):
    # (Re)create the SQLite file from scratch
    if path.exists():
        path.unlink()

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE regulatory_metrics (
            metric TEXT NOT NULL,
            year INTEGER NOT NULL,
            value_millions INTEGER NOT NULL,
            PRIMARY KEY (metric, year)
        );
        """
    )

    # Insert the key figures for December-2013 that appear in the scenario
    data_rows = [
        ("tier1_capital", 2013, 20086),
        ("risk_weighted_assets", 2013, 134935),
        # We can optionally store 2012 values to appear more realistic even if
        # they are not required for the calculation.
        ("tier1_capital", 2012, 20704),
        ("risk_weighted_assets", 2012, 109669),
    ]
    cur.executemany(
        "INSERT INTO regulatory_metrics (metric, year, value_millions) VALUES (?, ?, ?);",
        data_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_db(Path(args.output))


if __name__ == "__main__":
    main()
