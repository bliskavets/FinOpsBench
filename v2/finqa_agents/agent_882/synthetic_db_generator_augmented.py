import argparse
import sqlite3
import random

"""
This augmented generator creates a richer finance-style schema that contains
several business segments, individual metrics, and a link table that stores the
numerical values per (segment, metric, year).

Only two numbers are actually required to answer the target question, but many
irrelevant rows are inserted to make the environment noisier and the reasoning
path longer.
"""

SEGMENTS = [
    "Investing & Lending",  # <- the segment that matters
    "Investment Banking",
    "Institutional Client Services",
    "Investment Management",
]

METRICS = [
    ("equity securities", "USD (in millions)"),          # relevant
    ("debt securities and loans", "USD (in millions)"),  # noise
    ("total net revenues", "USD (in millions)"),         # relevant
    ("operating expenses", "USD (in millions)"),         # noise
    ("pre-tax earnings", "USD (in millions)"),           # noise
    # Extra distractors
    ("trading revenues", "USD (in millions)"),
    ("client assets", "USD (in millions)"),
]

#   (segment, metric, year) -> correct value, ONLY for rows we care about.
GROUND_TRUTH = {
    ("Investing & Lending", "equity securities", 2014): 4579,
    ("Investing & Lending", "total net revenues", 2014): 6825,
}

YEARS = [2015, 2014, 2013, 2012]


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS segment_metrics;
        DROP TABLE IF EXISTS segments;
        DROP TABLE IF EXISTS metrics;

        CREATE TABLE segments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE metrics(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            unit TEXT NOT NULL
        );

        CREATE TABLE segment_metrics(
            segment_id INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            value      REAL NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(id),
            FOREIGN KEY(metric_id)  REFERENCES metrics(id)
        );
        """
    )
    conn.commit()


def populate_static_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany("INSERT INTO segments(name) VALUES (?)", [(s,) for s in SEGMENTS])
    cur.executemany(
        "INSERT INTO metrics(name, unit) VALUES (?,?)",
        METRICS,
    )
    conn.commit()


def get_id(conn, table: str, name: str) -> int:
    cur = conn.cursor()
    cur.execute(f"SELECT id FROM {table} WHERE name = ?", (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    raise ValueError(f"{name} not found in {table}")


def populate_metric_values(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert ground-truth rows first.
    for (seg, metric, year), val in GROUND_TRUTH.items():
        cur.execute(
            "INSERT INTO segment_metrics(segment_id, metric_id, year, value) VALUES(?,?,?,?)",
            (
                get_id(conn, "segments", seg),
                get_id(conn, "metrics", metric),
                year,
                val,
            ),
        )

    # Insert a lot of distracting rows.
    for seg in SEGMENTS:
        for metric, _ in METRICS:
            for year in YEARS:
                key = (seg, metric, year)
                if key in GROUND_TRUTH:
                    # already inserted with true value
                    continue
                random_val = random.randint(800, 9000)  # totally arbitrary noise
                cur.execute(
                    "INSERT INTO segment_metrics(segment_id, metric_id, year, value) VALUES(?,?,?,?)",
                    (
                        get_id(conn, "segments", seg),
                        get_id(conn, "metrics", metric),
                        year,
                        random_val,
                    ),
                )
    conn.commit()


def create_db(output_path: str):
    conn = sqlite3.connect(output_path)
    create_schema(conn)
    populate_static_tables(conn)
    populate_metric_values(conn)
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB with extra noise and a multi-table schema.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination SQLite DB file.")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()