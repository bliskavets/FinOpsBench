import argparse
import os
import sqlite3
import random
from typing import List, Tuple

# ----------------------- Helper data ----------------------- #
YEARS: List[int] = list(range(2005, 2011))  # 2005-2010 inclusive

# Core metrics that actually matter for the task (first entry is the one we
# need for the final answer).  The rest are distractors.
CORE_METRICS: List[Tuple[str, str]] = [
    (
        "cash_cash_equivalents_and_short_term_investments",
        "Cash, cash equivalents and short-term investments held by the company",
    ),
    ("accounts_receivable_net", "Accounts receivable, net of allowances"),
    ("inventory", "Inventory at fiscal year-end"),
    ("working_capital", "Working capital"),
    (
        "annual_operating_cash_flow",
        "Cash provided by operating activities during the fiscal year",
    ),
]

# Additional distractor metrics to enlarge the DB
EXTRA_METRICS = [
    ("goodwill", "Goodwill on the balance sheet"),
    ("intangible_assets", "Intangible assets, net"),
    ("total_liabilities", "Total liabilities"),
    ("deferred_revenue", "Deferred revenue"),
    ("research_and_development_expense", "Annual R&D expense"),
]

ALL_METRICS = CORE_METRICS + EXTRA_METRICS

# The values that actually matter for our metric of interest (in millions)
TRUE_CASH_VALUES = {
    2006: 10110,
    2007: 15386,
    2008: 24490,
}

# ----------------------- DB creation ----------------------- #

def create_database(db_path: str):
    """Create a more complex synthetic finance DB with extra tables & noise.

    The schema is deliberately split so that an agent must do at least one
    join to obtain the needed values.  Irrelevant records and tables are also
    included to increase search space.
    """
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Base reference tables
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE metrics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL UNIQUE,
            description TEXT
        );
        """
    )

    # Values at company-wide (consolidated) level
    cur.execute(
        """
        CREATE TABLE metric_values (
            year_id   INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            value_millions INTEGER NOT NULL,
            PRIMARY KEY (year_id, metric_id),
            FOREIGN KEY (year_id)   REFERENCES years(id)   ON DELETE CASCADE,
            FOREIGN KEY (metric_id) REFERENCES metrics(id) ON DELETE CASCADE
        );
        """
    )

    # Irrelevant per-segment table to act as noise
    cur.executescript(
        """
        CREATE TABLE segments (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE segment_metric_values (
            segment_id INTEGER NOT NULL,
            year_id    INTEGER NOT NULL,
            metric_id  INTEGER NOT NULL,
            value_millions INTEGER NOT NULL,
            PRIMARY KEY (segment_id, year_id, metric_id),
            FOREIGN KEY (segment_id) REFERENCES segments(id) ON DELETE CASCADE,
            FOREIGN KEY (year_id)    REFERENCES years(id)    ON DELETE CASCADE,
            FOREIGN KEY (metric_id)  REFERENCES metrics(id)  ON DELETE CASCADE
        );
        """
    )

    # Populate years
    cur.executemany("INSERT INTO years (year) VALUES (?);", [(y,) for y in YEARS])

    # Populate metrics
    cur.executemany(
        "INSERT INTO metrics (name, description) VALUES (?, ?);", ALL_METRICS
    )

    # Fetch helper maps  (name->id, year->id)
    cur.execute("SELECT id, name FROM metrics;")
    metric_name_to_id = {name: mid for mid, name in cur.fetchall()}

    cur.execute("SELECT id, year FROM years;")
    year_to_id = {yr: yid for yid, yr in cur.fetchall()}

    # ------------- Insert consolidated metric values ------------- #
    # For the key metric, insert the true values for 2006-2008, plus random
    # decoys for other years.
    cash_metric_id = metric_name_to_id[
        "cash_cash_equivalents_and_short_term_investments"
    ]

    rows = []
    for yr in YEARS:
        yid = year_to_id[yr]
        if yr in TRUE_CASH_VALUES:
            val = TRUE_CASH_VALUES[yr]
        else:
            # Generate plausible but irrelevant numbers (between 8k and 30k)
            val = random.randint(8000, 30000)
        rows.append((yid, cash_metric_id, val))

    # Insert other metrics with random values to clutter the DB
    for metric_name in (m[0] for m in ALL_METRICS if m[0] != "cash_cash_equivalents_and_short_term_investments"):
        mid = metric_name_to_id[metric_name]
        for yr in YEARS:
            rows.append((year_to_id[yr], mid, random.randint(100, 50000)))

    cur.executemany(
        "INSERT INTO metric_values (year_id, metric_id, value_millions) VALUES (?, ?, ?);",
        rows,
    )

    # ------------- Insert noisy per-segment data ------------- #
    segments = [
        ("Americas",),
        ("EMEA",),
        ("Asia-Pacific",),
    ]
    cur.executemany("INSERT INTO segments (name) VALUES (?);", segments)

    # Make completely random per-segment data to mislead agents.
    cur.execute("SELECT id FROM segments;")
    segment_ids = [row[0] for row in cur.fetchall()]

    seg_rows = []
    for seg_id in segment_ids:
        for mid in metric_name_to_id.values():
            for yr in YEARS:
                seg_rows.append(
                    (
                        seg_id,
                        year_to_id[yr],
                        mid,
                        random.randint(50, 25000),
                    )
                )
    cur.executemany(
        """
        INSERT INTO segment_metric_values (segment_id, year_id, metric_id, value_millions)
        VALUES (?, ?, ?, ?);
        """,
        seg_rows,
    )

    conn.commit()
    conn.close()


# ----------------------- CLI entry-point ----------------------- #

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated DB should be stored",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
