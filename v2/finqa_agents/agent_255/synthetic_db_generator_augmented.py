import argparse
import sqlite3
import random

"""
This augmented generator creates a significantly more elaborate schema than the
one used in the minimal environment.  The structure purposefully introduces
extra indirection (companies –> reports –> segments) and unrelated rows so that
an agent must take several hops – yet the information required to answer the
question is still present and internally consistent.

Schema
======
companies
    company_id  INTEGER  PRIMARY KEY
    name        TEXT

segments
    segment_id  INTEGER  PRIMARY KEY
    code        TEXT                  -- canonical short name, e.g. "e&p"
    description TEXT

financial_reports
    report_id   INTEGER  PRIMARY KEY
    company_id  INTEGER  REFERENCES companies(company_id)
    year        INTEGER

report_segments
    report_id   INTEGER  REFERENCES financial_reports(report_id)
    segment_id  INTEGER  REFERENCES segments(segment_id)
    metric      TEXT                 -- e.g. "revenue", "expenses" …
    value       REAL                 -- numeric value (in millions USD)
    PRIMARY KEY (report_id, segment_id, metric)

Only the “revenue” metric is strictly required for the task, but we sprinkle in
additional metrics so the DB doesn’t look overly tailored.
"""

COMPANY_MAIN = 1  # the company the question is about
COMPANY_NOISE = 2  # an unrelated company to add decoy rows

# Canonical segment codes that appear in the narrative
SEGMENTS = [
    ("e&p", "Exploration & Production"),
    ("osm", "Oil Sands Mining"),
    ("ig", "Integrated Gas"),
    ("total", "Company-wide total"),
    # Extra, irrelevant segments that serve as distractors
    ("midstream", "Pipelines & Mid-stream services"),
    ("renewables", "Low-carbon & Renewables"),
]

YEARS = [2010, 2011, 2012, 2013]

# True revenue figures for COMPANY_MAIN in 2012 (taken from the scenario)
TRUE_2012_REVENUES = {
    "e&p": 14084.0,
    "osm": 1552.0,
    "ig": 2014.0,
    "total": 15688.0,
    # The distractor segments intentionally do NOT reconcile with the total.
    "midstream": 730.0,
    "renewables": 510.0,
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS companies (
            company_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS segments (
            segment_id INTEGER PRIMARY KEY,
            code TEXT NOT NULL UNIQUE,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS financial_reports (
            report_id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(company_id)
        );

        CREATE TABLE IF NOT EXISTS report_segments (
            report_id INTEGER NOT NULL,
            segment_id INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (report_id, segment_id, metric),
            FOREIGN KEY(report_id) REFERENCES financial_reports(report_id),
            FOREIGN KEY(segment_id) REFERENCES segments(segment_id)
        );
        """
    )
    conn.commit()


def seed_companies(conn: sqlite3.Connection):
    companies = [
        (COMPANY_MAIN, "ABC Energy"),
        (COMPANY_NOISE, "XYZ Hydrocarbons"),
    ]
    conn.executemany("INSERT OR IGNORE INTO companies (company_id, name) VALUES (?, ?);", companies)
    conn.commit()


def seed_segments(conn: sqlite3.Connection):
    cur = conn.cursor()
    for idx, (code, desc) in enumerate(SEGMENTS, start=1):
        cur.execute(
            "INSERT OR IGNORE INTO segments (segment_id, code, description) VALUES (?, ?, ?);",
            (idx, code, desc),
        )
    conn.commit()


def _segment_id_map(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute("SELECT code, segment_id FROM segments;")
    return {code: seg_id for code, seg_id in cur.fetchall()}


def seed_financials(conn: sqlite3.Connection):
    cur = conn.cursor()
    seg_id_map = _segment_id_map(conn)

    report_id = 1
    for company_id in (COMPANY_MAIN, COMPANY_NOISE):
        for year in YEARS:
            cur.execute(
                "INSERT OR IGNORE INTO financial_reports (report_id, company_id, year) VALUES (?, ?, ?);",
                (report_id, company_id, year),
            )

            # Determine revenue numbers
            if company_id == COMPANY_MAIN and year == 2012:
                # Use the ground-truth figures
                revenues = TRUE_2012_REVENUES
            else:
                # Generate random(ish) fake numbers for other years / other companies
                revenues = {
                    code: round(random.uniform(500.0, 16000.0), 1) for code, _ in SEGMENTS
                }
                # For years other than 2012 we try to keep "total" roughly the
                # sum of the first three core segments, but add noise so it need
                # not be perfectly exact – more realistic.
                core_sum = revenues["e&p"] + revenues["osm"] + revenues["ig"]
                revenues["total"] = round(core_sum * random.uniform(0.95, 1.05), 1)

            # Insert rows for each segment.  We add a few *other* metrics to
            # increase table size, though they are never used to answer the
            # target question.
            for code in revenues:
                seg_id = seg_id_map[code]

                # Revenue metric (essential)
                cur.execute(
                    """
                    INSERT OR REPLACE INTO report_segments (report_id, segment_id, metric, value)
                    VALUES (?, ?, 'revenue', ?)
                    """,
                    (report_id, seg_id, revenues[code]),
                )

                # Extras: fake expenses & assets
                expenses = round(revenues[code] * random.uniform(0.4, 0.9), 1)
                assets = round(revenues[code] * random.uniform(1.2, 3.5), 1)
                cur.execute(
                    "INSERT OR REPLACE INTO report_segments (report_id, segment_id, metric, value) VALUES (?, ?, 'expenses', ?);",
                    (report_id, seg_id, expenses),
                )
                cur.execute(
                    "INSERT OR REPLACE INTO report_segments (report_id, segment_id, metric, value) VALUES (?, ?, 'assets', ?);",
                    (report_id, seg_id, assets),
                )

            report_id += 1

    conn.commit()


def main(db_path: str):
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        seed_companies(conn)
        seed_segments(conn)
        seed_financials(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database",
    )
    args = parser.parse_args()

    main(args.output)
