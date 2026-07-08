import argparse
import random
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# AUGMENTED SYNTHETIC DATABASE GENERATOR
# ---------------------------------------------------------------------------
# The goal is to make the schema a little bit more realistic and harder to
# traverse.  Instead of a single table that already contains the target
# numbers, we split the information across multiple related tables and add a
# fair amount of distracting (irrelevant) data.
#
# Core idea:
#   1. Dimension table: debt_years(id, year_label)
#   2. Fact table: debt_maturities(id, year_id, segment, amount_thousands)
#      – segment indicates the category of the maturity schedule.  Only the
#        segment = "scheduled" entries correspond to the values in the
#        original scenario.  We will also insert several additional segments
#        ("projected", "stress_test", ...) with random numbers to increase the
#        noise.
#   3. Additional tables (loan_facilities, loan_interest_rates) are created
#      purely as distractors so that an agent must choose the right path.
# ---------------------------------------------------------------------------

# Canonical values used to answer the question (in thousands)
SCHEDULED_MATURITY_ROWS = [
    ("2019", 124_176),
    ("2020", 159_979),
    ("2021", 195_848),
    ("2022", 267_587),
    ("2023", 3_945_053),
    ("2024 and thereafter", 475_000),
]

# Extra year labels just to create a bigger dimension table
_EXTRA_YEAR_LABELS = ["2018", "2025", "2026", "2027 and thereafter"]

# Segment labels – only "scheduled" is relevant for the task
_SEGMENTS = ["scheduled", "projected", "stress_test"]

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Dimension table for years
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_label TEXT UNIQUE NOT NULL
        );
        """
    )

    # Fact table for maturities
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS debt_maturities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            segment TEXT NOT NULL,             -- e.g., scheduled / projected / stress_test
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (year_id) REFERENCES debt_years(id)
        );
        """
    )

    # Distractor tables ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS loan_facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_name TEXT NOT NULL,
            total_capacity INTEGER NOT NULL,
            currency TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS loan_interest_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_id INTEGER NOT NULL,
            as_of_date TEXT NOT NULL,
            rate_percent REAL NOT NULL,
            FOREIGN KEY (facility_id) REFERENCES loan_facilities(id)
        );
        """
    )

    conn.commit()


def _populate_dimension_years(cur: sqlite3.Cursor):
    # Collect all year labels (canonical + extras)
    all_years = {row[0] for row in SCHEDULED_MATURITY_ROWS}.union(_EXTRA_YEAR_LABELS)
    for yl in sorted(all_years):
        cur.execute("INSERT OR IGNORE INTO debt_years (year_label) VALUES (?);", (yl,))


def _populate_fact_maturities(cur: sqlite3.Cursor):
    # Insert the relevant scheduled values first
    for year_label, amount in SCHEDULED_MATURITY_ROWS:
        cur.execute("SELECT id FROM debt_years WHERE year_label = ?;", (year_label,))
        (year_id,) = cur.fetchone()
        cur.execute(
            """
            INSERT INTO debt_maturities (year_id, segment, amount_thousands)
            VALUES (?, 'scheduled', ?);
            """,
            (year_id, amount),
        )

    # Insert random numbers for the other segments (including for the same years)
    rng = random.Random(42)  # deterministic randomness for reproducibility
    all_year_labels = [row[0] for row in SCHEDULED_MATURITY_ROWS] + _EXTRA_YEAR_LABELS
    for year_label in all_year_labels:
        cur.execute("SELECT id FROM debt_years WHERE year_label = ?;", (year_label,))
        (year_id,) = cur.fetchone()
        # For each non-scheduled segment, generate a noise amount in roughly the
        # same magnitude order, so that naïve agents might get confused.
        for segment in filter(lambda s: s != "scheduled", _SEGMENTS):
            # Amount range: between 50,000 and 5,000,000 (thousands) – i.e., $50m – $5bn
            noise_amount = rng.randint(50_000, 5_000_000)
            cur.execute(
                """
                INSERT INTO debt_maturities (year_id, segment, amount_thousands)
                VALUES (?, ?, ?);
                """,
                (year_id, segment, noise_amount),
            )


def _populate_distractor_tables(cur: sqlite3.Cursor):
    # Very rough synthetic data; it is irrelevant for the question but makes the
    # DB look more realistic.
    facilities = [
        ("Revolving Credit Facility", 1_500_000, "USD"),
        ("Term A Loan", 1_500_000, "USD"),
        ("Term B-2 Loan", 1_140_000, "USD"),
        ("Term B-4 Loan", 500_000, "USD"),
    ]
    cur.executemany(
        "INSERT INTO loan_facilities (facility_name, total_capacity, currency) VALUES (?, ?, ?);",
        facilities,
    )

    # Insert some interest rate snapshots for each facility
    facility_ids = [row[0] for row in cur.execute("SELECT id FROM loan_facilities;").fetchall()]
    rng = random.Random(7)
    for fid in facility_ids:
        for date in ["2018-12-31", "2019-12-31", "2020-12-31"]:
            rate = round(rng.uniform(3.0, 6.0), 2)
            cur.execute(
                "INSERT INTO loan_interest_rates (facility_id, as_of_date, rate_percent) VALUES (?, ?, ?);",
                (fid, date, rate),
            )


def build_augmented_database(output_path: str):
    # Ensure directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(output_path)
    try:
        _create_schema(conn)
        cur = conn.cursor()
        _populate_dimension_years(cur)
        _populate_fact_maturities(cur)
        _populate_distractor_tables(cur)
        conn.commit()
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB for the maturity-schedule task.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination path for the sqlite database file")
    args = parser.parse_args()

    build_augmented_database(args.output)
    print(f"Augmented synthetic database generated at {args.output}")


if __name__ == "__main__":
    main()
