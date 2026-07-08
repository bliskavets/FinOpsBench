import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

###############################################################################
# Synthetic *augmented* finance database generator                            #
#                                                                             #
# The goal of this file is to create a considerably richer SQLite schema      #
# compared to the minimal one used in the "basic" environment.                #
#                                                                             #
# 1.  We normalise the previous single‐table design into two related tables:   #
#       • derivative_types  – catalogue of derivative instrument categories.   #
#       • notionals         – yearly notional amounts for each derivative.    #
#                                                                             #
# 2.  We store the amount together with the unit ("million" / "billion") so    #
#     an agent has to reason about unit conversion (extra hop).               #
#                                                                             #
# 3.  We introduce *many* distractor rows (other years, other instruments)     #
#     so that naïve agents may pick the wrong numbers.                         #
#                                                                             #
# 4.  Nevertheless, the essential rows that lead to the correct answer        #
#     (foreign-currency hedges vs. interest-rate swaps, fiscal year 2003) are  #
#     still present.                                                           #
###############################################################################

DB_DEFAULT_PATH = "synthetic_finance.db"

# --- Core data that must be present to solve the task ----------------------- #
MANDATORY_ROWS: List[Tuple[str, int, float, str]] = [
    # (derivative_name, year, amount, unit)
    ("foreign_currency_hedge", 2003, 1.29, "billion"),   # 1.29 B  = 1 290 M
    ("interest_rate_swap",    2003, 500,   "million"),   # 500 M

    # Keep the 2012 data from the basic environment (acts as additional noise
    # and makes the knowledge graph denser while still being factually
    # consistent with the scenario description).
    ("foreign_currency_hedge", 2012, 1.3,  "billion"),
    ("interest_rate_swap",    2012, 503,  "million"),
]

# Additional derivative categories purely for distraction
EXTRA_DERIVATIVE_TYPES = [
    "equity_option",
    "commodity_future",
    "credit_default_swap",
    "currency_option",
]

# Years we will sprinkle with random but plausible numbers for all derivative
# types (including the two that matter) – makes the DB more crowded.
EXTRA_YEARS = list(range(2000, 2020))
EXTRA_YEARS.remove(2003)  # already covered
EXTRA_YEARS.remove(2012)  # already covered


# --------------------------------------------------------------------------- #
#                          DB construction helpers                            #
# --------------------------------------------------------------------------- #

def create_schema(conn: sqlite3.Connection):
    """Create a normalised schema with foreign-key relationships."""
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS derivative_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS notionals (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            derivative_type_id INTEGER NOT NULL,
            fiscal_year        INTEGER NOT NULL,
            amount             REAL    NOT NULL,
            unit               TEXT    NOT NULL CHECK(unit IN ('million', 'billion')),
            FOREIGN KEY (derivative_type_id) REFERENCES derivative_types(id)
        );
        """
    )
    conn.commit()


def upsert_derivative_types(conn: sqlite3.Connection, names: List[str]):
    """Insert derivative names, ignore if already present, and return mapping."""
    for n in names:
        conn.execute(
            "INSERT OR IGNORE INTO derivative_types (name) VALUES (?);",
            (n,)
        )
    conn.commit()

    cur = conn.execute("SELECT id, name FROM derivative_types;")
    return {name: _id for _id, name in cur.fetchall()}


def insert_notional(conn: sqlite3.Connection, derivatives_map, name: str, year: int, amount: float, unit: str):
    conn.execute(
        """
        INSERT INTO notionals (derivative_type_id, fiscal_year, amount, unit)
        VALUES (?, ?, ?, ?);
        """,
        (derivatives_map[name], year, amount, unit)
    )


def populate_mandatory(conn: sqlite3.Connection, derivatives_map):
    for name, year, amount, unit in MANDATORY_ROWS:
        insert_notional(conn, derivatives_map, name, year, amount, unit)
    conn.commit()


def populate_distractors(conn: sqlite3.Connection, derivatives_map):
    rnd = random.Random(42)  # deterministic seed for reproducibility

    all_derivatives = list(derivatives_map.keys())
    for year in EXTRA_YEARS:
        for name in all_derivatives:
            # 10 % chance to skip inserting — simulates incomplete data sets.
            if rnd.random() < 0.10:
                continue

            # Generate a random amount between 10 million and 3 billion.
            if rnd.random() < 0.3:
                unit = "billion"
                amount = round(rnd.uniform(0.05, 3.0), 2)  # up to 3 B
            else:
                unit = "million"
                amount = round(rnd.uniform(10, 900), 1)    # up to 900 M

            insert_notional(conn, derivatives_map, name, year, amount, unit)
    conn.commit()


# --------------------------------------------------------------------------- #
#                          Public entry-point                                 #
# --------------------------------------------------------------------------- #

def generate_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # start fresh every time

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)

        # Prepare the full derivative list.
        complete_names: List[str] = [
            "foreign_currency_hedge",
            "interest_rate_swap",
            *EXTRA_DERIVATIVE_TYPES,
        ]
        derivatives_map = upsert_derivative_types(conn, complete_names)

        # Mandatory rows for solving the task.
        populate_mandatory(conn, derivatives_map)

        # Large batch of distractor rows to increase complexity.
        populate_distractors(conn, derivatives_map)

        conn.commit()
    finally:
        conn.close()


# --------------------------------------------------------------------------- #
#                               CLI                                           #
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where synthetic_finance.db will be created",
    )
    args = parser.parse_args()

    target_path = Path(args.output)
    if target_path.parent != Path('.'):
        target_path.parent.mkdir(parents=True, exist_ok=True)

    generate_database(target_path)
    print(f"Augmented synthetic database created at {target_path.resolve()}")