import argparse
import sqlite3
import random
from pathlib import Path


###############################################################################
# Synthetic Finance DB (Augmented) Generator
#
# This script builds an intentionally more complex schema than the initial
# version.  Information that is needed to answer the question (Space Systems
# operating profit for 2011-2013) is still present, but it now lives behind a
# small relational model with additional distracting data.
###############################################################################


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop existing objects so the script is idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS financial_metrics;
        DROP TABLE IF EXISTS metric_types;
        DROP TABLE IF EXISTS segments;
        """
    )

    cur.execute(
        """
        CREATE TABLE segments (
            segment_id     INTEGER PRIMARY KEY,
            name           TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metric_types (
            metric_type_id INTEGER PRIMARY KEY,
            name           TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_metrics (
            segment_id     INTEGER NOT NULL,
            year           INTEGER NOT NULL,
            metric_type_id INTEGER NOT NULL,
            value          REAL    NOT NULL,
            PRIMARY KEY (segment_id, year, metric_type_id),
            FOREIGN KEY (segment_id)     REFERENCES segments(segment_id),
            FOREIGN KEY (metric_type_id) REFERENCES metric_types(metric_type_id)
        );
        """
    )

    conn.commit()


###############################################################################
# Data population helpers
###############################################################################

SEGMENTS = [
    "Space Systems",
    "Aeronautics",
    "Missiles & Fire Control",
    "Rotary & Mission Systems",
]

METRIC_TYPES = [
    "net_sales",
    "operating_profit",
    "operating_margin",
    "backlog",
]

# Authoritative values for Space Systems operating profit (in millions)
SPACE_SYSTEMS_PROFITS = {
    2011: 1063,
    2012: 1083,
    2013: 1045,
}


def populate_reference_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert segments
    cur.executemany(
        "INSERT INTO segments(name) VALUES (?)",
        [(name,) for name in SEGMENTS],
    )

    # Insert metric types
    cur.executemany(
        "INSERT INTO metric_types(name) VALUES (?)",
        [(name,) for name in METRIC_TYPES],
    )
    conn.commit()


def _get_segment_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT segment_id FROM segments WHERE name = ?", (name,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Missing segment: {name}")
    return int(row[0])


def _get_metric_type_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.execute("SELECT metric_type_id FROM metric_types WHERE name = ?", (name,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Missing metric type: {name}")
    return int(row[0])


def populate_financial_metrics(conn: sqlite3.Connection):
    random.seed(42)  # Deterministic filler data
    cur = conn.cursor()

    # Cache IDs for ease of use
    seg_ids = {name: _get_segment_id(conn, name) for name in SEGMENTS}
    met_ids = {name: _get_metric_type_id(conn, name) for name in METRIC_TYPES}

    years = list(range(2010, 2016))

    for seg_name in SEGMENTS:
        for year in years:
            for metric_name in METRIC_TYPES:
                seg_id = seg_ids[seg_name]
                met_id = met_ids[metric_name]

                # Provide the authoritative numbers only for the three required
                # data points.  Everything else is random but plausible.
                if (
                    seg_name == "Space Systems"
                    and metric_name == "operating_profit"
                    and year in SPACE_SYSTEMS_PROFITS
                ):
                    value = SPACE_SYSTEMS_PROFITS[year]
                else:
                    # Generate pseudo-plausible distraction data.
                    if metric_name == "operating_profit":
                        value = random.randint(800, 1500)
                    elif metric_name == "net_sales":
                        value = random.randint(7000, 15000)
                    elif metric_name == "backlog":
                        value = random.randint(10000, 40000)
                    else:  # operating_margin (%), store as real number
                        value = round(random.uniform(8.0, 15.0), 1)

                cur.execute(
                    """
                    INSERT INTO financial_metrics (segment_id, year, metric_type_id, value)
                    VALUES (?,?,?,?)
                    """,
                    (seg_id, year, met_id, value),
                )

    conn.commit()


###############################################################################
# Orchestrator
###############################################################################

def generate_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_reference_tables(conn)
        populate_financial_metrics(conn)
    finally:
        conn.close()


###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    generate_db(db_path)
    print(f"Augmented synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
