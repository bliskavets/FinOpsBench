import argparse
import os
import sqlite3
from datetime import date, timedelta
import random

"""
Augmented synthetic finance database generator.
This version introduces a richer schema with multiple related tables
(date dimension, instrument dimension, impacts fact) as well as plenty
of distractor rows and additional metrics that are not necessary to
answer the target question (total fair-value impact on 2006-05-28).
"""


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Dimension: date
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_date (
            date_id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_iso TEXT UNIQUE NOT NULL,
            fiscal_year INTEGER NOT NULL,
            quarter TEXT,
            is_business_day INTEGER DEFAULT 1
        );
        """
    )

    # Dimension: instrument
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS dim_instrument (
            instrument_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            category TEXT,
            active_flag INTEGER DEFAULT 1
        );
        """
    )

    # Fact table: impacts
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fact_impacts (
            impact_id INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_id INTEGER NOT NULL,
            date_id INTEGER NOT NULL,
            metric_type TEXT NOT NULL,          -- e.g., 'fair_value', 'duration', etc.
            impact_millions REAL NOT NULL,
            FOREIGN KEY (instrument_id) REFERENCES dim_instrument(instrument_id),
            FOREIGN KEY (date_id) REFERENCES dim_date(date_id)
        );
        """
    )

    conn.commit()


def _get_or_create_date(conn: sqlite3.Connection, d: date):
    """Return date_id for the provided date, creating it if necessary."""
    iso = d.isoformat()
    fy = d.year  # simplistic mapping for synthetic data
    cur = conn.cursor()
    cur.execute("SELECT date_id FROM dim_date WHERE date_iso = ?", (iso,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(
        """INSERT INTO dim_date (date_iso, fiscal_year, quarter) VALUES (?,?,?)""",
        (iso, fy, _quarter_of_month(d.month)),
    )
    conn.commit()
    return cur.lastrowid


def _quarter_of_month(m: int) -> str:
    return {1: "Q1", 2: "Q1", 3: "Q1", 4: "Q2", 5: "Q2", 6: "Q2",
            7: "Q3", 8: "Q3", 9: "Q3", 10: "Q4", 11: "Q4", 12: "Q4"}[m]


def _get_or_create_instrument(conn: sqlite3.Connection, name: str, category: str):
    cur = conn.cursor()
    cur.execute("SELECT instrument_id FROM dim_instrument WHERE name = ?", (name,))
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(
        """INSERT INTO dim_instrument (name, category) VALUES (?, ?)""", (name, category)
    )
    conn.commit()
    return cur.lastrowid


# ---------------------------------------------------------------------------
# Seed core data required to answer the question
# ---------------------------------------------------------------------------

CORE_DATA = {
    "interest rate instruments": 8.0,
    "foreign currency instruments": 2.0,
    "commodity instruments": 2.0,
    "equity instruments": 1.0,
}

TARGET_DATE = date(2006, 5, 28)


# ---------------------------------------------------------------------------
# Additional synthetic noise to increase complexity
# ---------------------------------------------------------------------------

def seed_noise(conn: sqlite3.Connection, core_instrument_ids: dict):
    """Insert a variety of irrelevant but plausible rows."""
    cur = conn.cursor()

    # 1. Same instruments on other dates (2005-05-29 and 2006-06-01)
    other_dates = [date(2005, 5, 29), date(2006, 6, 1)]
    other_values = {
        "interest rate instruments": [18.0, 10.0],
        "foreign currency instruments": [1.0, 1.0],
        "commodity instruments": [1.0, 2.0],
        "equity instruments": [2013.0, 1.0],
    }
    for d in other_dates:
        date_id = _get_or_create_date(conn, d)
        for inst, vals in other_values.items():
            idx = 0 if d == other_dates[0] else 1
            impact = vals[idx]
            cur.execute(
                """INSERT INTO fact_impacts (instrument_id, date_id, metric_type, impact_millions)
                   VALUES (?,?,?,?)""",
                (core_instrument_ids[inst], date_id, "fair_value", impact),
            )

    # 2. Completely different instruments/categories (distractors) across many dates
    random.seed(42)
    categories = [
        "fixed income", "credit default swap", "equity option", "commodity future"
    ]
    metrics = ["fair_value", "duration", "vega"]
    base_date = date(2005, 1, 1)

    for _ in range(50):
        # create random date within 3 years span
        rnd_date = base_date + timedelta(days=random.randint(0, 1095))
        date_id = _get_or_create_date(conn, rnd_date)

        name = f"synthetic instrument {_}"  # unique each loop
        category = random.choice(categories)
        instrument_id = _get_or_create_instrument(conn, name, category)

        for metric in metrics:
            impact_val = round(random.uniform(0.5, 50.0), 2)
            cur.execute(
                """INSERT INTO fact_impacts (instrument_id, date_id, metric_type, impact_millions)
                   VALUES (?,?,?,?)""",
                (instrument_id, date_id, metric, impact_val),
            )

    conn.commit()


# ---------------------------------------------------------------------------
# Main seeding function
# ---------------------------------------------------------------------------

def seed_core(conn: sqlite3.Connection):
    cur = conn.cursor()
    # date
    target_date_id = _get_or_create_date(conn, TARGET_DATE)

    # instruments
    core_ids = {}
    for name in CORE_DATA.keys():
        # keep category the same as the prefix (for realism)
        category = name.split()[0]
        core_ids[name] = _get_or_create_instrument(conn, name, category)

    # impacts
    for inst, value in CORE_DATA.items():
        cur.execute(
            """INSERT INTO fact_impacts (instrument_id, date_id, metric_type, impact_millions)
               VALUES (?,?,?,?)""",
            (core_ids[inst], target_date_id, "fair_value", value),
        )

    conn.commit()
    return core_ids


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Remove old DB if exists so script is idempotent
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        core_ids = seed_core(conn)
        seed_noise(conn, core_ids)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
