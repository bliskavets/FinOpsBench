import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# This *augmented* DB generator builds on top of the simple version created in
# step-2.  We purposefully de-normalise some data and add a few extra tables so
# that tool-builders (and later, an agent) have to navigate a more complex
# schema to arrive at the same final answer.
# ---------------------------------------------------------------------------


def create_tables(cur):
    """Create the schema with several related tables."""
    # Dimension tables -------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            segment_id   INTEGER PRIMARY KEY,
            segment_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS regions (
            region_id   INTEGER PRIMARY KEY,
            region_name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Fact tables ------------------------------------------------------------
    # Sales broken down by (segment, region, year)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_region_sales (
            segment_id     INTEGER NOT NULL,
            region_id      INTEGER NOT NULL,
            year           INTEGER NOT NULL,
            sales_million  REAL    NOT NULL,
            PRIMARY KEY (segment_id, region_id, year),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id),
            FOREIGN KEY (region_id)  REFERENCES regions(region_id)
        );
        """
    )

    # Store pre-computed totals for convenience & a realistic touch.  The agent
    # *could* compute totals via SUMs, but tools will shield that complexity.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segment_total_sales (
            segment_id    INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            total_sales_million REAL NOT NULL,
            PRIMARY KEY (segment_id, year),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )

    # Extra distractor table – not needed for the answer – to increase noise
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS operating_profit (
            segment_id    INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            profit_million REAL NOT NULL,
            PRIMARY KEY (segment_id, year),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )


def populate_reference_data(cur):
    """Insert static lookup values for segments and regions."""
    segments = [
        (1, "Consumer Packaging"),
        (2, "Industrial Packaging"),  # distractor – not relevant
    ]
    regions = [
        (1, "North America"),
        (2, "Europe"),
        (3, "Asia"),
        (4, "Rest of World"),  # additional noise
    ]
    cur.executemany("INSERT OR IGNORE INTO segments VALUES (?, ?);", segments)
    cur.executemany("INSERT OR IGNORE INTO regions  VALUES (?, ?);", regions)


def populate_sales(cur):
    """Insert the numeric data that will ultimately allow calculation."""
    # Helper dictionaries to map names to IDs without re-querying DB.
    seg_id = {row[1]: row[0] for row in cur.execute("SELECT * FROM segments")}
    reg_id = {row[1]: row[0] for row in cur.execute("SELECT * FROM regions")}

    # -------------------- 2015 Consumer Packaging ---------------------------
    cp_2015_breakdown = [
        (seg_id["Consumer Packaging"], reg_id["North America"], 2015, 1900.0),
        (seg_id["Consumer Packaging"], reg_id["Europe"],        2015,  319.0),
        (seg_id["Consumer Packaging"], reg_id["Asia"],          2015,  682.0),
        # Tiny Rest-of-World slice, purely to ensure the sum equals the table
        (seg_id["Consumer Packaging"], reg_id["Rest of World"], 2015,   39.0),
    ]

    # Totals row matches the markdown table (2,940 million USD)
    cp_2015_total = (seg_id["Consumer Packaging"], 2015, 2940.0)

    # -------------------- 2014 Consumer Packaging (distractor) --------------
    cp_2014_breakdown = [
        (seg_id["Consumer Packaging"], reg_id["North America"], 2014, 2000.0),
        (seg_id["Consumer Packaging"], reg_id["Europe"],        2014,  365.0),
        (seg_id["Consumer Packaging"], reg_id["Asia"],          2014, 1000.0),
        (seg_id["Consumer Packaging"], reg_id["Rest of World"], 2014,   38.0),
    ]
    cp_2014_total = (seg_id["Consumer Packaging"], 2014, 3403.0)

    # -------------------- Industrial Packaging (noise) ----------------------
    ip_2015_breakdown = [
        (seg_id["Industrial Packaging"], reg_id["North America"], 2015, 5000.0),
        (seg_id["Industrial Packaging"], reg_id["Europe"],        2015, 2200.0),
    ]
    ip_2015_total = (seg_id["Industrial Packaging"], 2015, 7200.0)

    cur.executemany(
        "INSERT OR REPLACE INTO segment_region_sales VALUES (?,?,?,?);",
        cp_2015_breakdown + cp_2014_breakdown + ip_2015_breakdown,
    )
    cur.executemany(
        "INSERT OR REPLACE INTO segment_total_sales VALUES (?,?,?);",
        [cp_2015_total, cp_2014_total, ip_2015_total],
    )

    # A little extra distraction: operating profit numbers.
    profits = [
        (seg_id["Consumer Packaging"], 2015, -25.0),
        (seg_id["Consumer Packaging"], 2014, 178.0),
        (seg_id["Industrial Packaging"], 2015, 615.0),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO operating_profit VALUES (?,?,?);",
        profits,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB with a richer schema",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each time
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)
    populate_reference_data(cur)
    populate_sales(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
