import argparse
import sqlite3
import random
from pathlib import Path

"""Synthetic (augmented) database generator.

The goal of this file is to create a *richer* version of the simple
`synthetic_finance.db` produced in step-2.  It introduces additional tables,
relationships and plenty of distractor rows so that an agent must traverse a
longer path (via tools) to ultimately obtain the two numbers that matter:
    • 2010  –  securities borrowed   = 123 587 (in millions)
    • 2010  –  securities loaned     = 10 592 (in millions)
The correct values are still present, but they now live in a different table
and must be linked through foreign-keys from both a *metric* dimension table
and a *year* dimension table.
"""

# ---------------------------
# Helper data for generation
# ---------------------------

METRICS = [
    # real ones needed for the answer
    ("securities purchased under resale agreements", "financing"),
    ("securities borrowed", "financing"),
    ("securities sold under repurchase agreements", "financing"),
    ("securities loaned", "financing"),
    # extra distractors
    ("cash equivalents", "liquidity"),
    ("trading assets", "trading"),
    ("derivative receivables", "derivatives"),
    ("goodwill", "intangibles"),
    ("accrued interest payable", "liabilities"),
]

YEARS = [2008, 2009, 2010, 2011, 2012]

# Core amounts we *care* about – same as in the simple DB (in millions)
KEY_AMOUNTS = {
    (2010, "securities purchased under resale agreements"): 222_302,
    (2010, "securities borrowed"): 123_587,
    (2010, "securities sold under repurchase agreements"): 262_722,
    (2010, "securities loaned"): 10_592,
    (2009, "securities purchased under resale agreements"): 195_328,
    (2009, "securities borrowed"): 119_630,
    (2009, "securities sold under repurchase agreements"): 245_692,
    (2009, "securities loaned"): 7_835,
}

# We populate *other* (year, metric) pairs with random-ish numbers just to add
# noise.  The random seed is fixed so the DB is deterministic.
random.seed(42)

def _random_amount():
    """Return a random number in millions, not colliding with KEY_AMOUNTS."""
    return round(random.uniform(5_000, 300_000), 0)


# ---------------------------
# SQLite generation routine
# ---------------------------

SCHEMA_SQL = """
-- Dimension tables
CREATE TABLE IF NOT EXISTS metrics (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name    TEXT UNIQUE NOT NULL,
    category TEXT,
    is_active INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS years (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    yr      INTEGER UNIQUE NOT NULL,
    report  TEXT
);

-- Fact table
CREATE TABLE IF NOT EXISTS financing_amounts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_id   INTEGER NOT NULL,
    year_id     INTEGER NOT NULL,
    amount      REAL NOT NULL,
    FOREIGN KEY(metric_id) REFERENCES metrics(id),
    FOREIGN KEY(year_id)   REFERENCES years(id)
);

-- Completely irrelevant table (noise) – never used by the correct plan
CREATE TABLE IF NOT EXISTS adjustments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_id       INTEGER,
    year_id         INTEGER,
    adjustment_type TEXT,
    amount          REAL,
    FOREIGN KEY(metric_id) REFERENCES metrics(id),
    FOREIGN KEY(year_id)   REFERENCES years(id)
);
"""


def generate_augmented_db(db_path: str):
    """Create the augmented SQLite database at *db_path*."""

    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Build schema
    cur.executescript(SCHEMA_SQL)

    # 2. Insert metrics
    metric_id_map = {}  # name -> id
    for name, category in METRICS:
        cur.execute(
            "INSERT OR IGNORE INTO metrics (name, category) VALUES (?, ?)",
            (name, category),
        )
    conn.commit()
    # Retrieve IDs
    for row in cur.execute("SELECT id, name FROM metrics"):
        metric_id_map[row[1]] = row[0]

    # 3. Insert years
    year_id_map = {}
    for yr in YEARS:
        cur.execute(
            "INSERT OR IGNORE INTO years (yr, report) VALUES (?, ?)",
            (yr, f'Annual report {yr}')
        )
    conn.commit()
    for row in cur.execute("SELECT id, yr FROM years"):
        year_id_map[row[1]] = row[0]

    # 4. Populate financing_amounts table
    records = []
    for yr in YEARS:
        for metric_name, _ in METRICS:
            key = (yr, metric_name)
            amount = KEY_AMOUNTS.get(key, _random_amount())
            records.append((metric_id_map[metric_name], year_id_map[yr], amount))
    cur.executemany(
        "INSERT INTO financing_amounts (metric_id, year_id, amount) VALUES (?, ?, ?)",
        records,
    )

    # 5. Fill adjustments table with irrelevant noise
    dummy_adjustments = []
    adjustment_types = ["FX", "FV", "Accounting policy", "Restatement"]
    for _ in range(120):
        yr = random.choice(YEARS)
        metric_name, _ = random.choice(METRICS)
        dummy_adjustments.append(
            (
                metric_id_map[metric_name],
                year_id_map[yr],
                random.choice(adjustment_types),
                round(random.uniform(-2000, 2000), 2)
            )
        )
    cur.executemany(
        "INSERT INTO adjustments (metric_id, year_id, adjustment_type, amount) VALUES (?, ?, ?, ?)",
        dummy_adjustments,
    )

    conn.commit()
    conn.close()


# ---------------------------
# CLI entry-point
# ---------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    generate_augmented_db(args.output)
    print(f"[augmented] Synthetic database created at {args.output}")