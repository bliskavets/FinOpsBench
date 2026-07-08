import argparse
import random
import sqlite3
from pathlib import Path
from datetime import date

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* database generator purposefully introduces a richer schema and
substantially more (distracting) data than the minimal version.  The correct
answer to the target question is still derivable, but it now requires navigating
three separate tables (`entities`, `date_dim`, `performance_metrics`).

Schema
------
1. entities
   id (PK) | name | ticker | entity_type | sector

2. date_dim
   id (PK) | date_label | iso_date | year | month | day

3. performance_metrics
   id (PK) | entity_id (FK) | date_id (FK) | metric | value

   The `metric` column holds the metric name, e.g.  "cumulative_total_return",
   "revenue", "ebitda", etc.  Only *some* rows contain the cumulative return
   values needed for the question – the rest are red herrings designed to make
   reasoning harder for an agent that does not plan well.

The "extra" rows that are unrelated to the answer dramatically out-number the
relevant rows so that a blanket scan over the table is computationally and
cognitively expensive for an LLM agent.
"""

# -----------------------------------------------------------------------------
# CONSTANT DATA
# -----------------------------------------------------------------------------

# Core entities relevant to the problem
CORE_ENTITIES = [
    ("O'Reilly Automotive Inc.", "ORLY", "company", "Consumer Discretionary"),
    ("S&P 500 Retail Index", None, "index", None),
    ("S&P 500", None, "index", None),
]

# A handful of noisy but realistic entities to pollute the DB
NOISE_ENTITIES = [
    ("AutoZone Inc.", "AZO", "company", "Consumer Discretionary"),
    ("Advance Auto Parts", "AAP", "company", "Consumer Discretionary"),
    ("Genuine Parts Company", "GPC", "company", "Consumer Discretionary"),
    ("Tesla, Inc.", "TSLA", "company", "Consumer Discretionary"),
    ("Ford Motor Company", "F", "company", "Consumer Discretionary"),
]

# We store the exact date labels that appeared in the report so that the agent
# must match strings precisely.
DATE_LABELS = [
    "december 31 , 2009",
    "december 31 , 2010",
    "december 31 , 2011",
    "december 31 , 2012",
    "december 31 , 2013",
    "december 31 , 2014",
    "december 31 , 2015",
]

# Cumulative total return values exactly as present in the prompt (key = entity)
CUMULATIVE_RETURN_CORE = {
    "O'Reilly Automotive Inc.": {
        "december 31 , 2010": 100,
        "december 31 , 2011": 132,
        "december 31 , 2012": 148,
        "december 31 , 2013": 213,
        "december 31 , 2014": 319,
        "december 31 , 2015": 419,
    },
    "S&P 500 Retail Index": {
        "december 31 , 2010": 100,
        "december 31 , 2011": 103,
        "december 31 , 2012": 128,
        "december 31 , 2013": 185,
        "december 31 , 2014": 203,
        "december 31 , 2015": 252,
    },
    "S&P 500": {
        "december 31 , 2010": 100,
        "december 31 , 2011": 100,
        "december 31 , 2012": 113,
        "december 31 , 2013": 147,
        "december 31 , 2014": 164,
        "december 31 , 2015": 163,
    },
}

# Helper to fabricate random but plausible noise metrics
OTHER_METRICS = [
    "revenue",
    "ebitda",
    "net_income",
    "dividend_yield",
    "cash_flow",
]

# -----------------------------------------------------------------------------
# DATABASE CREATION LOGIC
# -----------------------------------------------------------------------------


def reset_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE entities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            ticker TEXT,
            entity_type TEXT NOT NULL,   -- company / index
            sector TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE date_dim (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_label TEXT NOT NULL UNIQUE,
            iso_date TEXT, -- YYYY-MM-DD for convenience
            year INTEGER,
            month INTEGER,
            day INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE performance_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id INTEGER NOT NULL,
            date_id INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY(entity_id) REFERENCES entities(id),
            FOREIGN KEY(date_id) REFERENCES date_dim(id),
            UNIQUE(entity_id, date_id, metric)
        );
        """
    )

    conn.commit()


def populate_entities(cur: sqlite3.Cursor):
    # Insert core + noise entities
    for row in CORE_ENTITIES + NOISE_ENTITIES:
        cur.execute(
            "INSERT INTO entities (name, ticker, entity_type, sector) VALUES (?, ?, ?, ?)",
            row,
        )


def date_label_to_iso(label: str) -> str:
    # crude conversion (assumes label like "december 31 , 2010") => YYYY-MM-DD
    parts = label.replace(",", "").split()
    month_name, day_str, year_str = parts[0], parts[1], parts[2]
    month = {
        "january": 1,
        "february": 2,
        "march": 3,
        "april": 4,
        "may": 5,
        "june": 6,
        "july": 7,
        "august": 8,
        "september": 9,
        "october": 10,
        "november": 11,
        "december": 12,
    }[month_name.lower()]
    day = int(day_str)
    year = int(year_str)
    return date(year, month, day).isoformat()


def populate_dates(cur: sqlite3.Cursor):
    for lbl in DATE_LABELS:
        iso = date_label_to_iso(lbl)
        y, m, d = map(int, iso.split("-"))
        cur.execute(
            "INSERT INTO date_dim (date_label, iso_date, year, month, day) VALUES (?, ?, ?, ?, ?)",
            (lbl, iso, y, m, d),
        )


def get_entity_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM entities WHERE name = ?", (name,))
    row = cur.fetchone()
    assert row, f"Entity '{name}' not found right after insertion!"
    return row[0]


def get_date_id(cur: sqlite3.Cursor, date_label: str) -> int:
    cur.execute("SELECT id FROM date_dim WHERE date_label = ?", (date_label,))
    row = cur.fetchone()
    assert row, f"Date '{date_label}' not found right after insertion!"
    return row[0]


def populate_core_cumulative_returns(cur: sqlite3.Cursor):
    for entity_name, values_by_date in CUMULATIVE_RETURN_CORE.items():
        entity_id = get_entity_id(cur, entity_name)
        for date_label, val in values_by_date.items():
            date_id = get_date_id(cur, date_label)
            cur.execute(
                "INSERT INTO performance_metrics (entity_id, date_id, metric, value) VALUES (?, ?, 'cumulative_total_return', ?)",
                (entity_id, date_id, val),
            )


def populate_noise_metrics(cur: sqlite3.Cursor):
    # For every entity (core + noise) and every date create random other metrics
    cur.execute("SELECT id FROM entities")
    all_entity_ids = [row[0] for row in cur.fetchall()]

    cur.execute("SELECT id FROM date_dim")
    all_date_ids = [row[0] for row in cur.fetchall()]

    for entity_id in all_entity_ids:
        for date_id in all_date_ids:
            for metric in OTHER_METRICS:
                # ~10% sparsity to avoid exploding DB size while still being noisy
                if random.random() < 0.1:
                    value = round(random.uniform(10, 5000), 2)
                    cur.execute(
                        "INSERT OR IGNORE INTO performance_metrics (entity_id, date_id, metric, value) VALUES (?, ?, ?, ?)",
                        (entity_id, date_id, metric, value),
                    )


def create_augmented_database(db_path: Path):
    reset_database(db_path)

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        cur = conn.cursor()

        populate_entities(cur)
        populate_dates(cur)
        populate_core_cumulative_returns(cur)
        populate_noise_metrics(cur)

        conn.commit()


# -----------------------------------------------------------------------------
# CLI ENTRY-POINT
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database with distracting noise data.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Output path for the generated SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    create_augmented_database(db_path)
    print(f"Augmented synthetic database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
