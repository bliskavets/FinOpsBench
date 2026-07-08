import argparse
import sqlite3
import random

"""
Augmented Synthetic Finance DB Generator
---------------------------------------
This version purposefully introduces a *richer* schema and a lot of additional
rows so that solving the original task (percentage change in the allowance for
loan losses from 2008 to 2009 *at the beginning of the year*) requires a
multi-step path through the data model and the accompanying tools.

Schema
======
1. metrics
   * metric_id  INTEGER  PRIMARY KEY AUTOINCREMENT
   * name        TEXT     UNIQUE  – human-readable metric name

2. yearly_financials
   * year              INTEGER  – fiscal year (e.g. 2009)
   * metric_id         INTEGER  – FK → metrics(metric_id)
   * amount_millions   INTEGER  – stored in millions of USD
   * PRIMARY KEY (year, metric_id)

Only one metric – "allowance for loan losses at beginning of year" – is
strictly necessary for the correct answer, but we populate many additional
metrics and years (with pseudo-random numbers) to **distract** an agent and make
schema exploration mandatory.
"""

# ---------------------------------------------------------------------------
# Helper – deterministic random filler for irrelevant data
# ---------------------------------------------------------------------------
RND = random.Random(42)


def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Fresh start – drop previous content if it exists
    cur.execute("PRAGMA foreign_keys = ON")
    cur.execute("DROP TABLE IF EXISTS yearly_financials")
    cur.execute("DROP TABLE IF EXISTS metrics")

    # Create tables
    cur.execute(
        """
        CREATE TABLE metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT UNIQUE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE yearly_financials (
            year            INTEGER NOT NULL,
            metric_id       INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            PRIMARY KEY (year, metric_id),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        )
        """
    )

    # ------------------------------------------------------------------
    # 1. Insert metric catalogue (one *relevant* + several distractors)
    # ------------------------------------------------------------------
    metric_names = [
        "allowance for loan losses at beginning of year",  # <– relevant
        "gross credit losses",
        "gross recoveries",
        "net credit (losses) recoveries (ncls)",
        "total provision for credit losses",
        "allowance for loan losses at end of year",
        "allowance for credit losses on unfunded lending commitments",
        "some irrelevant metric A",
        "some irrelevant metric B",
    ]

    cur.executemany(
        "INSERT INTO metrics (name) VALUES (?)",
        [(name,) for name in metric_names],
    )

    # Map name → id for convenience
    cur.execute("SELECT metric_id, name FROM metrics")
    id_by_name = {name: m_id for m_id, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # 2. Populate required *allowance at beginning of year* numbers
    # ------------------------------------------------------------------
    allowance_begin = {
        2005: 8000,
        2006: 8500,
        2007: 8940,
        2008: 16117,  # <- needed
        2009: 29616,  # <- needed
        2010: 33000,
        2011: 35000,
    }

    relevant_metric_id = id_by_name["allowance for loan losses at beginning of year"]
    cur.executemany(
        "INSERT INTO yearly_financials (year, metric_id, amount_millions) VALUES (?, ?, ?)",
        [(yr, relevant_metric_id, amt) for yr, amt in allowance_begin.items()],
    )

    # ------------------------------------------------------------------
    # 3. Fill **lots** of unrelated rows for noise
    # ------------------------------------------------------------------
    other_metric_ids = [m_id for name, m_id in id_by_name.items() if name != "allowance for loan losses at beginning of year"]
    years = list(range(2005, 2012))

    filler_rows = []
    for m_id in other_metric_ids:
        for yr in years:
            filler_rows.append((yr, m_id, RND.randint(1000, 50000)))

    cur.executemany(
        "INSERT INTO yearly_financials (year, metric_id, amount_millions) VALUES (?, ?, ?)",
        filler_rows,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI ENTRY POINT
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
