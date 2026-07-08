import argparse
import sqlite3
import random
import datetime

"""
synthetic_db_generator_augmented.py
---------------------------------
This generator builds a *richer* SQLite database than the minimal version used
in step-2.  The goal is to create additional tables, rows and relationships so
that an LLM agent has to navigate a more complex schema (and potential
"distractor" data) to obtain the final answer.

Schema overview
===============
1. equity_plan_categories
       plan_id INTEGER  PRIMARY KEY
       plan_category TEXT UNIQUE NOT NULL

2. equity_plan_metrics           -- key/value metrics per plan
       plan_id  INTEGER  NOT NULL  REFERENCES equity_plan_categories(plan_id)
       metric   TEXT     NOT NULL  -- e.g. "issued", "remaining", "wavg_price"
       value    REAL     NOT NULL  -- stored as REAL to accommodate either int
                                    -- or float; caller casts as needed
       PRIMARY KEY (plan_id, metric)

3. stock_prices   (noise – not used for the answer but increases complexity)
       trade_date TEXT  -- ISO date, YYYY-MM-DD
       close      REAL

4. executive_compensation (noise table)
       exec_name TEXT
       total_comp REAL

Only tables 1 & 2 contain the information required to answer the question.  We
also insert *additional* plan categories so that a naïve keyword search could
be mis-led (e.g. a category with the words "NOT approved by security holders").
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1️⃣  Core tables for the equity-plan data
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_plan_categories (
            plan_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_category TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_plan_metrics (
            plan_id INTEGER NOT NULL REFERENCES equity_plan_categories(plan_id),
            metric  TEXT    NOT NULL,
            value   REAL    NOT NULL,
            PRIMARY KEY (plan_id, metric)
        );
        """
    )

    # 2️⃣  Two extra, irrelevant tables ------------------------------------------------

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_prices (
            trade_date TEXT,
            close      REAL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS executive_compensation (
            exec_name  TEXT,
            total_comp REAL
        );
        """
    )

    conn.commit()


def _insert_plan(cur: sqlite3.Cursor, category: str, metrics: dict):
    """Insert a plan category row along with its metrics."""
    cur.execute(
        "INSERT INTO equity_plan_categories(plan_category) VALUES (?);",
        (category,),
    )
    plan_id = cur.lastrowid

    for metric_name, metric_value in metrics.items():
        cur.execute(
            "INSERT INTO equity_plan_metrics(plan_id, metric, value) VALUES (?, ?, ?);",
            (plan_id, metric_name, metric_value),
        )


def populate_equity_plan_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Remove any existing rows so the generator is idempotent
    cur.executescript(
        """
        DELETE FROM equity_plan_metrics;
        DELETE FROM equity_plan_categories;
        """
    )

    # --- Canonical category *approved* by security holders (this one matters) ---
    _insert_plan(
        cur,
        "equity compensation plans approved by security holders",
        {
            "issued": 1_471_449,          # to be issued upon exercise
            "remaining": 3_578_241,       # still available
            "wavg_price": 136.62,
        },
    )

    # --- Distractor categories --------------------------------------------------------
    _insert_plan(
        cur,
        "equity compensation plans NOT approved by security holders",
        {
            "issued": 500_000,
            "remaining": 2_500_000,
            "wavg_price": 50.00,
        },
    )

    _insert_plan(
        cur,
        "employee stock purchase plan",
        {
            "issued": 25_000,
            "remaining": 75_000,
            "wavg_price": 100.00,
        },
    )

    conn.commit()


def populate_noise_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Populate stock_prices with one year of fake data (365 rows)
    today = datetime.date.today()
    for i in range(365):
        day = today - datetime.timedelta(days=i)
        # Simulate a price between $80 and $180
        price = round(random.uniform(80.0, 180.0), 2)
        cur.execute(
            "INSERT INTO stock_prices(trade_date, close) VALUES (?, ?);",
            (day.isoformat(), price),
        )

    # Executive compensation noise
    execs = [
        ("Alice Smith", 3_200_000),
        ("Bob Johnson", 4_100_000),
        ("Carla Reyes", 5_500_000),
        ("David Zhou", 2_750_000),
    ]
    cur.executemany(
        "INSERT INTO executive_compensation(exec_name, total_comp) VALUES (?, ?);",
        execs,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the SQLite file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    # Create / overwrite the database file
    conn = sqlite3.connect(args.output)

    try:
        create_schema(conn)
        populate_equity_plan_data(conn)
        populate_noise_tables(conn)
        print(f"Augmented synthetic finance database generated at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
