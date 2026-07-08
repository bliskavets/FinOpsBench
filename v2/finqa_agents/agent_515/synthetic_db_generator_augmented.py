import argparse
import random
import sqlite3
from pathlib import Path

"""
Augmented synthetic database generator
-------------------------------------
The goal is to create a database that still contains the information needed to
compute the ratio between the 2014 net derivative receivable exposures of the
rating buckets
    * "aaa/aaa to aa-/aa3"  (shorthand used in the code: "AAA_BUCKET")
    * "a+/a1 to a-/a3"      (shorthand used in the code: "A_BUCKET")

but now the data are spread over several tables with a richer schema and a
variety of additional – irrelevant – data that should make the agent’s job a
bit harder.

Schema
------
1. rating_category(id INTEGER PRIMARY KEY, name TEXT UNIQUE, s_and_p_equiv TEXT, moodys_equiv TEXT)
2. exposure_metric(id INTEGER PRIMARY KEY, metric_name TEXT UNIQUE)   -- e.g. "net_exposure", "avg", "peak", ...
3. derivative_exposure(
       rating_id   INTEGER,
       year        INTEGER,
       metric_id   INTEGER,
       exposure    REAL,
       FOREIGN KEY (rating_id)  REFERENCES rating_category(id),
       FOREIGN KEY (metric_id)  REFERENCES exposure_metric(id),
       PRIMARY KEY  (rating_id, year, metric_id)
   )
4. comments(id INTEGER PRIMARY KEY, comment TEXT)  -- pure noise

Only the line where metric_name == "net_exposure" and year == 2014 is required
for the final answer; everything else is filler.
"""

RATING_BUCKETS = [
    ("aaa/aaa to aa-/aa3", "AA range", "Aa range"),
    ("a+/a1 to a-/a3",     "A range",  "A range"),
    ("bbb+/baa1 to bbb-/baa3", "BBB range", "Baa range"),
    ("bb+/ba1 to b-/b3",      "BB/B range", "Ba/B range"),
    ("ccc+/caa1 and below",   "CCC and below", "Caa and below"),
]

# Net exposure values needed for the answer (in millions)
ANSWER_RELEVANT_EXPOSURES = {
    ("aaa/aaa to aa-/aa3", 2014): 19202,
    ("a+/a1 to a-/a3",     2014): 13940,
}

# Net exposure values for 2013 / irrelevant extra years
OTHER_NET_EXPOSURES = {
    ("aaa/aaa to aa-/aa3", 2013): 12953,
    ("a+/a1 to a-/a3",     2013): 12930,
    ("bbb+/baa1 to bbb-/baa3", 2014): 19008,
    ("bbb+/baa1 to bbb-/baa3", 2013): 15220,
    ("bb+/ba1 to b-/b3",      2014): 6384,
    ("bb+/ba1 to b-/b3",      2013): 6806,
    ("ccc+/caa1 and below",   2014): 837,
    ("ccc+/caa1 and below",   2013): 3415,
}

# Generate a bunch of irrelevant exposures for other metrics and years to create noise
def _generate_noise_exposures():
    years = [2012, 2015, 2016]
    metrics = ["avg", "peak", "dre"]
    noise = []
    for (name, _, _), yr, metric in [(rb, y, m) for rb in RATING_BUCKETS for y in years for m in metrics]:
        # fabricate a plausible random exposure value
        base = random.randint(500, 25000)
        noise.append(((name, yr, metric, float(base))))
    return noise


def create_db(db_path: str):
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE rating_category (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT UNIQUE NOT NULL,
            s_and_p_equiv   TEXT,
            moodys_equiv    TEXT
        );

        CREATE TABLE exposure_metric (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name  TEXT UNIQUE NOT NULL
        );

        CREATE TABLE derivative_exposure (
            rating_id   INTEGER,
            year        INTEGER,
            metric_id   INTEGER,
            exposure    REAL,
            PRIMARY KEY (rating_id, year, metric_id),
            FOREIGN KEY (rating_id)  REFERENCES rating_category(id),
            FOREIGN KEY (metric_id)  REFERENCES exposure_metric(id)
        );

        CREATE TABLE comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            comment TEXT
        );
        """
    )

    # Populate rating_category
    cur.executemany(
        "INSERT INTO rating_category(name, s_and_p_equiv, moodys_equiv) VALUES (?, ?, ?);",
        RATING_BUCKETS,
    )

    # Populate exposure_metric table
    metrics = ["net_exposure", "avg", "peak", "dre"]
    cur.executemany(
        "INSERT INTO exposure_metric(metric_name) VALUES (?);",
        [(m,) for m in metrics],
    )

    # Helper to fetch id by name
    def _rid(name):
        cur.execute("SELECT id FROM rating_category WHERE name = ?;", (name,))
        return cur.fetchone()[0]

    def _mid(metric):
        cur.execute("SELECT id FROM exposure_metric WHERE metric_name = ?;", (metric,))
        return cur.fetchone()[0]

    # Insert answer-relevant net exposures first
    net_metric_id = _mid("net_exposure")
    rows = []
    for (name, year), val in {**ANSWER_RELEVANT_EXPOSURES, **OTHER_NET_EXPOSURES}.items():
        rows.append((_rid(name), year, net_metric_id, float(val)))

    cur.executemany(
        "INSERT INTO derivative_exposure(rating_id, year, metric_id, exposure) VALUES (?, ?, ?, ?);",
        rows,
    )

    # Insert noise exposures
    noise = _generate_noise_exposures()
    noise_rows = [(_rid(name), yr, _mid(metric), val) for (name, yr, metric, val) in noise]
    cur.executemany(
        "INSERT INTO derivative_exposure(rating_id, year, metric_id, exposure) VALUES (?, ?, ?, ?);",
        noise_rows,
    )

    # Add a handful of random comments (pure distractors)
    cur.executemany(
        "INSERT INTO comments(comment) VALUES (?);",
        [(f"Random comment #{i}",) for i in range(1, 11)],
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to SQLite DB file.")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
