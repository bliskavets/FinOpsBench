import argparse
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic DB generator (minimal version)
# -----------------------------------------------------------------------------
# The database only contains what is strictly necessary to answer the benchmark
# question «What was the total BlackRock business segment figures for 2010 and
# 2011?».
#
# Schema
# ------
# business_segment_earnings
#     segment_name         TEXT   -- e.g. "blackrock", "asset management"
#     fiscal_year          INTEGER-- 4-digit year
#     earnings_million_usd INTEGER-- positive / negative whole-million figure
#
# The generator is *deterministic*: it inserts a handful of rows that reflect
# the scenario narrative plus a few distractors so that agents cannot simply
# fetch the only row in the table.
# -----------------------------------------------------------------------------

def build_db(db_path: Path) -> None:
    """Create SQLite database with the synthetic finance data."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop table if the generator is re-run
    cur.execute("DROP TABLE IF EXISTS business_segment_earnings;")

    cur.execute(
        """
        CREATE TABLE business_segment_earnings (
            segment_name TEXT NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            earnings_million_usd INTEGER NOT NULL,
            PRIMARY KEY (segment_name, fiscal_year)
        );
        """
    )

    rows = [
        # Data points actually required for the benchmark
        ("blackrock", 2011, 361),
        ("blackrock", 2010, 351),

        # Some additional segments to add a bit of noise
        ("corporate & institutional banking", 2011, 1900),
        ("corporate & institutional banking", 2010, 1800),
        ("asset management group", 2011, 141),
        ("asset management group", 2010, 137),
        ("residential mortgage banking", 2011, 87),
        ("residential mortgage banking", 2010, 269),
    ]

    cur.executemany(
        "INSERT INTO business_segment_earnings (segment_name, fiscal_year, earnings_million_usd) VALUES (?, ?, ?);",
        rows,
    )

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_db(db_path)

    print(f"Synthetic database created at {db_path}")


if __name__ == "__main__":
    main()
