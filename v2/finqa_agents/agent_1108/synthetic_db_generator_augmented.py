import argparse
import sqlite3
import random
from pathlib import Path


def create_augmented_db(db_path: str):
    """Create a richer SQLite database modelling several financial metrics over multiple
    years as well as some distracting data.  The schema is deliberately more
    granular than the minimal version so that an agent must perform a couple of
    indirections (look-ups) before it can fetch the net revenue numbers that are
    ultimately needed to answer the question.
    """

    # Ensure a clean start
    Path(db_path).unlink(missing_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Core tables (normalised) that hold yearly company-wide metrics.
    # ------------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metric_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(year_id) REFERENCES years(id),
            FOREIGN KEY(metric_id) REFERENCES metrics(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Some extra (irrelevant for our task) tables to increase complexity.
    # ------------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE quarterly_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
            amount REAL NOT NULL,
            FOREIGN KEY(year_id) REFERENCES years(id),
            FOREIGN KEY(metric_id) REFERENCES metrics(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE business_segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE segment_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES business_segments(id),
            FOREIGN KEY(year_id) REFERENCES years(id),
            FOREIGN KEY(metric_id) REFERENCES metrics(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate look-up tables.
    # ------------------------------------------------------------------

    years = list(range(2014, 2020))  # 2014-2019 inclusive
    cur.executemany("INSERT INTO years (fiscal_year) VALUES (?);", [(y,) for y in years])

    metric_infos = [
        ("net_revenue", "Total operating revenues net of fuel & purchased power"),
        ("gross_margin", "Operating revenue minus cost of goods sold"),
        ("operating_income", "Earnings before interest & taxes"),
        ("net_income", "Profit after taxes"),
    ]
    cur.executemany("INSERT INTO metrics (name, description) VALUES (?, ?);", metric_infos)

    # Business segments just to generate noise.
    segments = ["Residential", "Commercial", "Industrial", "Other"]
    cur.executemany("INSERT INTO business_segments (segment_name) VALUES (?);", [(s,) for s in segments])

    # ------------------------------------------------------------------
    # Helper dictionaries to map year/metric names back to their IDs.
    # ------------------------------------------------------------------

    cur.execute("SELECT id, fiscal_year FROM years;")
    year_id_map = {row[1]: row[0] for row in cur.fetchall()}

    cur.execute("SELECT id, name FROM metrics;")
    metric_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate *metric_values* (the table ultimately carrying the truth we need).
    # For every metric & year we insert a value; only the two net_revenue numbers
    # pertinent to the task are fixed, everything else is randomly generated to
    # act as distractors.
    # ------------------------------------------------------------------

    rng = random.Random(42)  # deterministic
    rows = []
    for yr in years:
        for m in metric_id_map.keys():
            if m == "net_revenue" and yr == 2016:
                amount = 644.2  # hard-coded from the original document
            elif m == "net_revenue" and yr == 2017:
                amount = 626.8  # hard-coded from the original document
            else:
                # Generate semi-realistic random figures in millions
                base = 500 if m == "net_revenue" else 100
                variability = 100 if m == "net_revenue" else 30
                amount = round(base + rng.uniform(-variability, variability), 1)
            rows.append((year_id_map[yr], metric_id_map[m], amount))

    cur.executemany(
        "INSERT INTO metric_values (year_id, metric_id, amount) VALUES (?, ?, ?);",
        rows,
    )

    # ------------------------------------------------------------------
    # Populate quarterly and segment tables with bogus yet plausible data so
    # they look attractive to an agent but are ultimately irrelevant.
    # ------------------------------------------------------------------

    quarterly_rows = []
    for yr in years:
        for m in metric_id_map.values():
            yearly_base = rng.uniform(50, 200)
            for q in range(1, 5):
                quarterly_rows.append((year_id_map[yr], m, q, round(yearly_base + rng.uniform(-10, 10), 2)))

    cur.executemany(
        "INSERT INTO quarterly_values (year_id, metric_id, quarter, amount) VALUES (?, ?, ?, ?);",
        quarterly_rows,
    )

    segment_rows = []
    # First fetch segment IDs
    cur.execute("SELECT id FROM business_segments;")
    segment_ids = [r[0] for r in cur.fetchall()]
    for seg_id in segment_ids:
        for yr in years:
            for m in metric_id_map.values():
                seg_amount = round(rng.uniform(10, 300), 2)
                segment_rows.append((seg_id, year_id_map[yr], m, seg_amount))

    cur.executemany(
        "INSERT INTO segment_metrics (segment_id, year_id, metric_id, amount) VALUES (?, ?, ?, ?);",
        segment_rows,
    )

    # Finalise DB
    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the DB will be saved")
    args = parser.parse_args()
    create_augmented_db(args.output)
