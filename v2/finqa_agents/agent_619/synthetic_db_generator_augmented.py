import argparse
import os
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

# --------------------------------------------------------------------------------------
# AUGMENTED SYNTHETIC DB GENERATOR
# --------------------------------------------------------------------------------------
# The goal of this version is to create a significantly richer schema than the minimal
# version used in the earlier steps.  The *business-critical* information required to
# answer the question is still present, but it is now buried within a more realistic
# data-model that includes extra tables, foreign-key relationships and plenty of
# irrelevant (distractor) data.
# --------------------------------------------------------------------------------------

# --------------------------------
# CONSTANT DATA FOR THE MAIN ANSWER
# --------------------------------
OFFICER_NAME_STANDARD = "j . wayne leonard"
TARGET_GRANT_YEAR = 2008
TARGET_OPTION_COUNT = 175_000
TARGET_EXERCISE_PRICE = 108.20

# --------------------------------------------------------------------------------------
# Helper functions for generating dummy / distractor content
# --------------------------------------------------------------------------------------

def _random_date(year: int):
    """Return a random date within *year* as ISO-format string."""
    start = date(year, 1, 1)
    end = date(year, 12, 31)
    delta = end - start
    return (start + timedelta(days=random.randint(0, delta.days))).isoformat()


def _generate_dummy_executives(n: int):
    first_names = [
        "alex", "blake", "casey", "drew", "elliott", "frankie", "grey", "hayden",
        "jackie", "kai", "luke", "morgan", "nicky", "phoenix", "quinn",
    ]
    surnames = [
        "anderson", "brown", "clark", "davis", "evans", "garcia", "hernandez",
        "johnson", "martinez", "nelson", "ortiz", "perez", "roberts", "turner",
    ]
    people = []
    for _ in range(n):
        name = f"{random.choice(first_names)} {random.choice(surnames)}"
        # sprinkle in odd punctuation similar to the real data to make naive string
        # matching harder.
        if random.random() < 0.3:
            name = name.replace(" ", " . ")
        people.append(name)
    return people


# --------------------------------------------------------------------------------------
# SCHEMA CREATION
# --------------------------------------------------------------------------------------

def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop existing objects for idempotency
    cur.executescript(
        """
        PRAGMA foreign_keys = OFF;
        DROP TABLE IF EXISTS option_grants;
        DROP TABLE IF EXISTS executives;
        DROP TABLE IF EXISTS pricing_history;
        DROP TABLE IF EXISTS equity_plans;
        DROP TABLE IF EXISTS other_compensation;
        DROP TABLE IF EXISTS stock_split_events;
        PRAGMA foreign_keys = ON;
        """
    )

    cur.execute(
        """
        CREATE TABLE executives (
            executive_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            hire_date TEXT,
            department TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE equity_plans (
            plan_id INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_name TEXT NOT NULL,
            description TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE option_grants (
            grant_id INTEGER PRIMARY KEY AUTOINCREMENT,
            executive_id INTEGER NOT NULL,
            plan_id INTEGER NOT NULL,
            grant_year INTEGER NOT NULL,
            grant_date TEXT NOT NULL,
            option_count INTEGER NOT NULL,
            vested BOOLEAN DEFAULT 0,
            FOREIGN KEY (executive_id) REFERENCES executives(executive_id),
            FOREIGN KEY (plan_id)     REFERENCES equity_plans(plan_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE pricing_history (
            year INTEGER PRIMARY KEY,
            exercise_price REAL NOT NULL,
            volatility REAL,
            valuation_method TEXT DEFAULT 'Black-Scholes'
        )
        """
    )

    # Some entirely irrelevant tables
    cur.execute(
        """
        CREATE TABLE other_compensation (
            comp_id INTEGER PRIMARY KEY AUTOINCREMENT,
            executive_id INTEGER,
            comp_type TEXT,
            amount REAL,
            year INTEGER,
            FOREIGN KEY (executive_id) REFERENCES executives(executive_id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE stock_split_events (
            split_id INTEGER PRIMARY KEY AUTOINCREMENT,
            effective_date TEXT,
            ratio TEXT,
            notes TEXT
        )
        """
    )

    conn.commit()


# --------------------------------------------------------------------------------------
# POPULATE DATA — include the ground-truth records *plus* a lot of distractors.
# --------------------------------------------------------------------------------------

def _populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert dummy equity plans (only one is actually used for the relevant grant)
    plan_names = [
        "Long-Term Incentive 2006-2008",
        "Executive Equity 2007-2009",
        "Annual Stock Option Plan",
    ]
    for name in plan_names:
        cur.execute(
            "INSERT INTO equity_plans (plan_name, description) VALUES (?, ?)",
            (name, f"Synthetic description for {name}"),
        )
    conn.commit()

    # Fetch plan ids for later use
    cur.execute("SELECT plan_id, plan_name FROM equity_plans")
    plan_map = {row[1]: row[0] for row in cur.fetchall()}

    # Insert the *true* executive first so we know the ID
    cur.execute(
        "INSERT INTO executives (name, hire_date, department) VALUES (?, ?, ?)",
        (OFFICER_NAME_STANDARD, _random_date(1998), "Executive Suite"),
    )
    leonard_id = cur.lastrowid

    # Insert lots of dummy executives
    for name in _generate_dummy_executives(50):
        cur.execute(
            "INSERT OR IGNORE INTO executives (name, hire_date, department) VALUES (?, ?, ?)",
            (name, _random_date(random.randint(1990, 2015)), random.choice(["Finance", "Legal", "HR", "Ops", "IT"]))
        )
    conn.commit()

    # Insert pricing history — include many years around the target
    for yr, price in [
        (2006, 95.50),
        (2007, 102.30),
        (2008, TARGET_EXERCISE_PRICE),  # the important one
        (2009, 96.75),
        (2010, 88.20),
    ]:
        cur.execute(
            "INSERT INTO pricing_history (year, exercise_price, volatility) VALUES (?, ?, ?)",
            (yr, price, round(random.uniform(0.2, 0.5), 2)),
        )
    conn.commit()

    # Helpful lambda to randomly choose a non-target executive id
    def random_exec_id():
        cur.execute(
            "SELECT executive_id FROM executives WHERE executive_id != ? ORDER BY RANDOM() LIMIT 1",
            (leonard_id,),
        )
        return cur.fetchone()[0]

    # Insert *Leonard's* relevant grant (this is what the question cares about)
    cur.execute(
        """
        INSERT INTO option_grants (executive_id, plan_id, grant_year, grant_date, option_count, vested)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            leonard_id,
            plan_map["Long-Term Incentive 2006-2008"],
            TARGET_GRANT_YEAR,
            _random_date(TARGET_GRANT_YEAR),
            TARGET_OPTION_COUNT,
            0,
        ),
    )

    # Now add *lots* of noisy grants for other execs across multiple years
    for _ in range(300):
        cur.execute(
            """
            INSERT INTO option_grants (executive_id, plan_id, grant_year, grant_date, option_count, vested)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                random_exec_id(),
                random.choice(list(plan_map.values())),
                random.randint(2005, 2012),
                _random_date(random.randint(2005, 2012)),
                random.randint(1_000, 60_000),
                random.choice([0, 1]),
            ),
        )
    conn.commit()

    # Dummy other compensation rows (noise only)
    for _ in range(500):
        cur.execute(
            "INSERT INTO other_compensation (executive_id, comp_type, amount, year) VALUES (?, ?, ?, ?)",
            (
                random_exec_id(),
                random.choice(["bonus", "severance", "perks", "deferred"]),
                round(random.uniform(5_000, 500_000), 2),
                random.randint(2000, 2015),
            ),
        )
    conn.commit()

    # A few fake stock-split events
    for year, ratio in [(2002, "2:1"), (2005, "3:2"), (2011, "5:4")]:
        cur.execute(
            "INSERT INTO stock_split_events (effective_date, ratio, notes) VALUES (?, ?, ?)",
            (_random_date(year), ratio, "Generated dummy split"),
        )
    conn.commit()


# --------------------------------------------------------------------------------------
# MAIN ENTRY POINT
# --------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB with rich schema and distractor data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    if output_path.exists():
        output_path.unlink()  # fresh build every time for determinism

    conn = sqlite3.connect(output_path)
    try:
        _create_schema(conn)
        _populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    # Make the random elements reproducible for evaluation purposes
    random.seed(42)
    main()
