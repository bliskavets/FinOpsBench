import argparse
import os
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
===================================

This script builds a **richer / noisier** SQLite database than the original
`synthetic_db_generator.py`.  The objective is to preserve the information
required to compute the dollar change between 2007 and 2008 for the line‐item
"investment income (loss) net", while surrounding it with extra structure and
irrelevant data so that tool-using agents must follow a multi-step reasoning
path.

Schema overview
---------------
1. years
   • year_id INTEGER PRIMARY KEY  (e.g. 2006, 2007 …)

2. metrics
   • metric_id   INTEGER PRIMARY KEY AUTOINCREMENT
   • metric_name TEXT    UNIQUE NOT NULL              -- canonical name
   • statement   TEXT                                -- e.g. "Income Statement"

3. metric_aliases
   • alias       TEXT    UNIQUE NOT NULL              -- variant spelling / label
   • metric_id   INTEGER  NOT NULL REFERENCES metrics(metric_id)

4. financial_data
   • year_id     INTEGER NOT NULL REFERENCES years(year_id)
   • metric_id   INTEGER NOT NULL REFERENCES metrics(metric_id)
   • amount_millions REAL NOT NULL
   • PRIMARY KEY (year_id, metric_id)

5. noisy_numbers   -- decoy table **not** needed for the answer
   • id INTEGER PRIMARY KEY AUTOINCREMENT
   • description TEXT
   • bogus_value REAL

The required figures are stored the *canonical* way:
   metric_name = "investment income (loss) net" (lower-case canonical form)
   amounts     = 2006 → 990 , 2007 → 601 , 2008 → 89   (in millions)

Several aliases are inserted (mixed case, punctuation variants) so that an
agent may need to resolve a name into the canonical metric_id before fetching
the numbers.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _reset_db(path: str):
    if os.path.exists(path):
        os.remove(path)
    # ensure parent directory exists
    Path(path).parent.mkdir(parents=True, exist_ok=True)


def _create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE years (
            year_id INTEGER PRIMARY KEY
        );

        CREATE TABLE metrics (
            metric_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT UNIQUE NOT NULL,
            statement   TEXT
        );

        CREATE TABLE metric_aliases (
            alias     TEXT UNIQUE NOT NULL,
            metric_id INTEGER NOT NULL,
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );

        CREATE TABLE financial_data (
            year_id  INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY (year_id)  REFERENCES years(year_id),
            FOREIGN KEY (metric_id) REFERENCES metrics(metric_id)
        );

        -- Completely irrelevant decoy numbers
        CREATE TABLE noisy_numbers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT,
            bogus_value REAL
        );
        """
    )


def _populate_reference_data(cur: sqlite3.Cursor):
    # 1) years
    cur.executemany("INSERT INTO years(year_id) VALUES (?)", [(y,) for y in range(2005, 2011)])

    # 2) metrics (add a handful of irrelevant ones as well)
    metrics_to_insert = [
        ("total revenue",               "Income Statement"),
        ("operating income",            "Income Statement"),
        ("net income",                  "Income Statement"),
        ("investment income (loss) net","Other Income"),  # <- the relevant metric
        ("earnings per share",          "Per-Share"),
    ]
    cur.executemany("INSERT INTO metrics(metric_name, statement) VALUES (?, ?)", metrics_to_insert)

    # map canonical name to generated metric_id for later use
    cur.execute("SELECT metric_id FROM metrics WHERE metric_name = ?", ("investment income (loss) net",))
    investment_metric_id = cur.fetchone()[0]

    # 3) Aliases – include various spellings / capitalisations
    aliases = [
        ("Investment Income (Loss) Net", investment_metric_id),
        ("INVESTMENT INCOME-LOSS NET",  investment_metric_id),
        ("investment income net",        investment_metric_id),
    ]
    cur.executemany("INSERT INTO metric_aliases(alias, metric_id) VALUES (?, ?)", aliases)

    # 4) financial_data – first seed the relevant metric for 2006-2008
    relevant_rows = [
        (2006, investment_metric_id, 990),
        (2007, investment_metric_id, 601),
        (2008, investment_metric_id, 89),
    ]
    cur.executemany(
        "INSERT INTO financial_data(year_id, metric_id, amount_millions) VALUES (?, ?, ?)",
        relevant_rows,
    )

    # add distracting rows for other metrics / years
    cur.execute("SELECT metric_id FROM metrics WHERE metric_name != ?", ("investment income (loss) net",))
    other_metric_ids = [row[0] for row in cur.fetchall()]
    for year in range(2005, 2011):
        for m_id in other_metric_ids:
            amount = random.uniform(100, 5000)  # random filler
            cur.execute(
                "INSERT OR IGNORE INTO financial_data(year_id, metric_id, amount_millions) VALUES (?, ?, ?)",
                (year, m_id, round(amount, 2)),
            )

    # 5) noisy_numbers (unrelated)
    lorem = [
        ("Arbitrary ratio A",  42.17),
        ("Fictitious KPI B",   3.1415),
        ("Red herring value",  0.007),
    ]
    cur.executemany("INSERT INTO noisy_numbers(description, bogus_value) VALUES (?, ?)", lorem)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def build_db(db_path: str = "synthetic_finance.db"):
    _reset_db(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _populate_reference_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database (will be overwritten).",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
