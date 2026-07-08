import argparse
import random
import sqlite3
from pathlib import Path

"""
Augmented synthetic database generator for the depreciation & amortisation task.

Compared with the basic generator, the data model is normalised and contains
several additional tables and many irrelevant rows/metrics that act as
potential distractors for an agent.  The *true* values needed to solve the
benchmark question are still present, but they are now buried inside a richer
schema so that a reasoning-capable agent must perform (at least) the
following hops:

  Segment name  –(segments.id)→  Metrics rows  –(metric_types.id)→  amount
  + filtering on year via years.id

The database file is written to the path supplied via the --output argument
(default: synthetic_finance.db).
"""

###############################################################################
# Helper functions
###############################################################################

def _create_schema(conn: sqlite3.Connection):
    """Create all tables required for the augmented schema."""
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        -- Reference tables --------------------------------------------------
        CREATE TABLE IF NOT EXISTS segments (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL,
            region_code  TEXT          -- optional short code
        );

        CREATE TABLE IF NOT EXISTS years (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year   INTEGER UNIQUE NOT NULL,
            notes  TEXT
        );

        CREATE TABLE IF NOT EXISTS metric_types (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT UNIQUE NOT NULL,   -- e.g. "DA", "CAPEX"
            description TEXT
        );

        -- Fact table --------------------------------------------------------
        CREATE TABLE IF NOT EXISTS segment_metrics (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id    INTEGER NOT NULL REFERENCES segments(id),
            year_id       INTEGER NOT NULL REFERENCES years(id),
            metric_type   INTEGER NOT NULL REFERENCES metric_types(id),
            amount_mm     REAL    NOT NULL,    -- value is *millions* USD
            UNIQUE(segment_id, year_id, metric_type)
        );
        """
    )


def _seed_reference_data(conn: sqlite3.Connection):
    """Populate reference tables: segments, years, metric_types."""
    # ------------------------------------------------------------------
    # Segments
    # ------------------------------------------------------------------
    segments = [
        ("americas", "AMER"),
        ("europe", "EMEA"),
        ("asia pacific", "APAC"),
        ("global operations and corporate functions", "GOCF"),
        ("africa", "AFR"),            # distractor
        ("middle east", "ME"),        # distractor
    ]
    conn.executemany("INSERT OR IGNORE INTO segments (name, region_code) VALUES (?, ?);", segments)

    # ------------------------------------------------------------------
    # Years (2005-2010)
    # ------------------------------------------------------------------
    years = [(y,) for y in range(2005, 2011)]
    conn.executemany("INSERT OR IGNORE INTO years (year) VALUES (?);", years)

    # ------------------------------------------------------------------
    # Metric types – only one is relevant (DA) but add more noise.
    # ------------------------------------------------------------------
    metric_types = [
        ("DA", "Depreciation & Amortisation"),
        ("CAPEX", "Capital Expenditure"),
        ("OPEX", "Operating Expenses"),
        ("REV", "Revenue"),
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO metric_types (code, description) VALUES (?, ?);",
        metric_types,
    )


def _fetch_id(conn: sqlite3.Connection, table: str, column: str, value):
    row = conn.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value,)).fetchone()
    if row is None:
        raise RuntimeError(f"Value '{value}' not found in {table}.{column}")
    return row[0]


def _seed_metrics(conn: sqlite3.Connection):
    """Insert metrics data (both relevant and irrelevant)."""
    # Helper ID look-ups (cached locally for speed)
    id_segment = lambda name: _fetch_id(conn, "segments", "name", name)
    id_year = lambda yr: _fetch_id(conn, "years", "year", yr)
    id_metric = lambda code: _fetch_id(conn, "metric_types", "code", code)

    da = id_metric("DA")

    # ------------------------------------------------------------------
    # TRUE values needed for the benchmark (Depreciation & Amortisation 2008)
    # ------------------------------------------------------------------
    required_rows = [
        # segment,   year, amount
        ("americas", 2008, 78.5),
        ("europe", 2008, 57.0),
        ("asia pacific", 2008, 25.6),
        # Keep other years identical to base dataset (not strictly necessary)
        ("americas", 2007, 66.9),
        ("europe", 2007, 60.7),
        ("asia pacific", 2007, 22.7),
        ("americas", 2006, 56.7),
        ("europe", 2006, 46.5),
        ("asia pacific", 2006, 18.7),
    ]

    data_rows = [
        (
            id_segment(seg),
            id_year(yr),
            da,
            amt,
        )
        for seg, yr, amt in required_rows
    ]

    # ------------------------------------------------------------------
    # Add multiple irrelevant metric rows to increase noise.
    # ------------------------------------------------------------------
    random.seed(42)
    all_segments = [row[0] for row in conn.execute("SELECT name FROM segments")]  # list of names
    all_years = [row[0] for row in conn.execute("SELECT year FROM years")]
    other_metrics = [m for m in ["CAPEX", "OPEX", "REV"]]

    for seg in all_segments:
        for yr in all_years:
            for code in other_metrics:
                amount = random.uniform(10.0, 500.0)
                data_rows.append(
                    (
                        id_segment(seg),
                        id_year(yr),
                        id_metric(code),
                        round(amount, 2),
                    )
                )

    # Also insert DA for other segments/years (distractors).
    for seg in ["global operations and corporate functions", "africa", "middle east"]:
        for yr in [2006, 2007, 2008, 2009]:
            amount = random.uniform(20.0, 150.0)
            data_rows.append(
                (
                    id_segment(seg),
                    id_year(yr),
                    da,
                    round(amount, 2),
                )
            )

    # ------------------------------------------------------------------
    # Bulk insert
    # ------------------------------------------------------------------
    conn.executemany(
        """
        INSERT OR IGNORE INTO segment_metrics (segment_id, year_id, metric_type, amount_mm)
        VALUES (?, ?, ?, ?);
        """,
        data_rows,
    )


###############################################################################
# Entry-point
###############################################################################

def create_augmented_db(db_path: Path):
    conn = sqlite3.connect(db_path)

    try:
        _create_schema(conn)
        _seed_reference_data(conn)
        _seed_metrics(conn)
        conn.commit()
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    create_augmented_db(db_path)
    print(f"Augmented synthetic database generated at {db_path.resolve()}")


if __name__ == "__main__":
    main()