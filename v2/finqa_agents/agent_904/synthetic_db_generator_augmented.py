import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* generator builds a considerably richer SQLite data-set than
`synthetic_db_generator.py`.  It keeps the original business fact that the
HR Solutions segment earned USD 2 111 m in 2010 and that this represented
25 % of Aon’s consolidated revenue – information that is required to answer

    "If HR Solutions generated 25 % of total revenues, what were the total
     revenues for Aon in 2010 (in millions)?".

The new schema purposely adds indirections, extra years, many additional
segments and a collection of unrelated metrics in order to increase the search
space an agent has to navigate.  Only a *subset* of the rows is useful.

Schema
------
segments (segment_id INTEGER PK, name TEXT UNIQUE)
metrics  (metric_id  INTEGER PK, name  TEXT UNIQUE, unit TEXT)
financial_facts (
        year        INTEGER,
        segment_id  INTEGER,
        metric_id   INTEGER,
        value       REAL,
        PRIMARY KEY(year, segment_id, metric_id),
        FOREIGN KEY(segment_id) REFERENCES segments(segment_id),
        FOREIGN KEY(metric_id)  REFERENCES metrics(metric_id)
)

The significant facts that MUST stay consistent with the real scenario:
    HR Solutions – 2010 – revenue_m      : 2 111
    HR Solutions – 2010 – share_pct      : 25.0

Everything else (other segments, years, decoy metrics) is randomly generated
and *not* required to answer the target question.  Nevertheless, numbers are
picked so that *if* an agent decided to derive total revenue by summing all
segment revenues it would still end up with the correct 8 444 figure.
"""

# --------------------------------------------------------------------------- #
#  Data to keep consistent with the scenario                                  #
# --------------------------------------------------------------------------- #
MANDATORY_FACTS = [
    # year, segment, metric, value
    (2010, "HR Solutions", "revenue_m", 2111.0),
    (2010, "HR Solutions", "share_pct", 25.0),
]

# Extra segments we sprinkle in – their 2010 revenues are chosen so that the
# total across *all* segments equals 8 444 (the correct answer).  These rows
# are not strictly necessary but make the DB look more realistic.
EXTRA_SEGMENTS_2010 = [
    ("Risk Solutions", 5000.0),
    ("Reinsurance Solutions", 1333.0),
]

# Some additional metric names
ADDITIONAL_METRICS = [
    ("operating_income_m", "USD m"),
    ("operating_margin_pct", "%"),
    ("employee_headcount", "people"),
]

# Years for which we will create random noisy data (decoy)
YEARS = list(range(2008, 2013))

random.seed(42)


def create_schema(cur):
    cur.executescript(
        """
        PRAGMA foreign_keys=ON;

        DROP TABLE IF EXISTS financial_facts;
        DROP TABLE IF EXISTS metrics;
        DROP TABLE IF EXISTS segments;

        CREATE TABLE segments (
            segment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT UNIQUE NOT NULL
        );

        CREATE TABLE metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT UNIQUE NOT NULL,
            unit      TEXT
        );

        CREATE TABLE financial_facts (
            year        INTEGER NOT NULL,
            segment_id  INTEGER NOT NULL,
            metric_id   INTEGER NOT NULL,
            value       REAL    NOT NULL,
            PRIMARY KEY (year, segment_id, metric_id),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id),
            FOREIGN KEY (metric_id)  REFERENCES metrics(metric_id)
        );
        """
    )


def get_or_create(cur, table: str, key_col: str, key_val: str):
    cur.execute(f"SELECT rowid FROM {table} WHERE {key_col} = ?", (key_val,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(f"INSERT INTO {table}({key_col}) VALUES(?)", (key_val,))
    return cur.lastrowid


def insert_metric(cur, name: str, unit: str):
    return get_or_create(cur, "metrics", "name", name)


def insert_segment(cur, name: str):
    return get_or_create(cur, "segments", "name", name)


def add_fact(cur, year: int, segment: str, metric: str, value: float, unit=""):
    segment_id = insert_segment(cur, segment)
    metric_id = insert_metric(cur, metric, unit)
    cur.execute(
        """
        INSERT OR REPLACE INTO financial_facts(year, segment_id, metric_id, value)
        VALUES (?, ?, ?, ?)
        """,
        (year, segment_id, metric_id, value),
    )


def populate_random_decoy_data(cur):
    """Populate the DB with plenty of decoy facts so that the agent needs to
    identify the *relevant* ones.  We purposely generate plausible-looking
    numbers that do *not* give away the answer directly.
    """
    # Insert additional metrics first
    for metric_name, unit in ADDITIONAL_METRICS:
        insert_metric(cur, metric_name, unit)

    # For every segment & year, fill random values for the decoy metrics
    all_segments = {name for _, name, _, _ in MANDATORY_FACTS}
    all_segments.update(name for name, _ in EXTRA_SEGMENTS_2010)
    all_segments.update(["Cyber Solutions", "Wealth Solutions"])  # more noise

    for seg in all_segments:
        insert_segment(cur, seg)

    decoy_metric_ids = [
        insert_metric(cur, m, u) for m, u in ADDITIONAL_METRICS
    ]

    for yr in YEARS:
        for seg in all_segments:
            seg_id = insert_segment(cur, seg)
            # Skip duplicate creation for the mandatory metrics – those will be
            # handled separately later.
            for m_id in decoy_metric_ids:
                value = round(random.uniform(50, 5000), 2)
                cur.execute(
                    """
                    INSERT OR REPLACE INTO financial_facts(year, segment_id, metric_id, value)
                    VALUES (?, ?, ?, ?)
                    """,
                    (yr, seg_id, m_id, value),
                )



def create_database(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)

    # --------------------------------------------------------------------- #
    # Insert *mandatory* facts from the scenario                            #
    # --------------------------------------------------------------------- #
    for year, segment, metric, value in MANDATORY_FACTS:
        unit = "USD m" if metric.endswith("_m") else "%"
        add_fact(cur, year, segment, metric, value, unit)

    # --------------------------------------------------------------------- #
    # Insert the extra segment revenues (so that sum = 8 444)               #
    # --------------------------------------------------------------------- #
    for seg, revenue in EXTRA_SEGMENTS_2010:
        add_fact(cur, 2010, seg, "revenue_m", revenue, "USD m")

    # We can assign arbitrary share_pct to other segments as long as they
    # sum to 75 % (to make data self-consistent).  Distribute proportionally.
    total_other_rev = sum(r for _, r in EXTRA_SEGMENTS_2010)
    for seg, revenue in EXTRA_SEGMENTS_2010:
        pct = 75.0 * revenue / total_other_rev
        add_fact(cur, 2010, seg, "share_pct", pct, "%")

    # --------------------------------------------------------------------- #
    # Populate large amount of *irrelevant* noisy data                      #
    # --------------------------------------------------------------------- #
    populate_random_decoy_data(cur)

    conn.commit()
    conn.close()


# --------------------------------------------------------------------------- #
#  Entry-point                                                                #
# --------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB file to create",
    )
    args = parser.parse_args()

    create_database(Path(args.output))


if __name__ == "__main__":
    main()
