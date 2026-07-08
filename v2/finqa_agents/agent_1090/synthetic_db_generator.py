import argparse
import sqlite3
from pathlib import Path


def build_database(db_path: Path) -> None:
    """Create a tiny SQLite DB containing only the information needed to
    compute the requested percentage (plus a few extra rows for realism).
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Aggregate Printing-Papers sales for each year (global figures)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS total_printing_papers_sales (
            year INTEGER PRIMARY KEY,
            sales_millions REAL NOT NULL  -- values already expressed in millions USD
        );
        """
    )

    # Values are taken directly from the markdown table in the scenario
    total_sales_rows = [
        (2013, 6205.0),
        (2014, 5720.0),
        (2015, 5031.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO total_printing_papers_sales(year, sales_millions) VALUES (?, ?);",
        total_sales_rows,
    )

    # ------------------------------------------------------------------
    # 2. Regional net sales for Printing-Papers (a subset: North America)
    #    We store both the original *billions* figure and a convenience
    #    column in millions so that different tools may expose one or the
    #    other representation.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS region_printing_papers_net_sales (
            region TEXT NOT NULL,
            year   INTEGER NOT NULL,
            sales_billion REAL NOT NULL,  -- as reported in scenario
            sales_millions REAL GENERATED ALWAYS AS (sales_billion * 1000) STORED,
            PRIMARY KEY (region, year)
        );
        """
    )

    regional_rows = [
        ("North America", 2013, 2.6),
        ("North America", 2014, 2.1),  # <- critical value for the answer
        ("North America", 2015, 1.9),
        # add a couple of distractor regions so the DB does not look trivial
        ("Brazil", 2014, 1.1),
        ("Brazil", 2015, 0.878),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO region_printing_papers_net_sales(region, year, sales_billion) VALUES (?, ?, ?);",
        regional_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()

    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)
    print(f"Synthetic database generated at {db_path}")


if __name__ == "__main__":
    main()
