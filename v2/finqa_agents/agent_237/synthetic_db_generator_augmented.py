import argparse
import random
import sqlite3
from pathlib import Path

# -----------------------------------------------------------------------------
# Synthetic DB Generator (Augmented version)
# -----------------------------------------------------------------------------
# This script creates a richer SQLite database than the minimal one created in
# `synthetic_db_generator.py`.  The purpose is to provide more tables / rows so
# that the reasoning chain to the final answer is longer and contains
# distractors for an agent.
#
# Schema overview
# ---------------
# 1. valuation_periods
#       id              INTEGER  PK
#       period_label    TEXT     -- e.g. "balance at may 31 2014"
#       calendar_year   INTEGER  -- convenience column (2014, 2015, ...)
#
# 2. valuation_balances
#       id              INTEGER  PK
#       period_id       INTEGER  FK -> valuation_periods.id
#       amount          INTEGER  -- balance (signed, in thousands)
#       currency        TEXT     -- e.g. "USD" (all USD in our data)
#       is_adjusted     INTEGER  -- 0 = as reported, 1 = adjusted (only 0 rows matter)
#
# 3. tax_allowance_components   (distractor – not required to solve the task)
#       id              INTEGER  PK
#       period_id       INTEGER  FK -> valuation_periods.id
#       component_name  TEXT
#       component_amt   INTEGER
#
# 4. misc_events   (completely irrelevant table to add noise)
#       id              INTEGER  PK
#       event_date      TEXT
#       description     TEXT
# -----------------------------------------------------------------------------

def create_tables(cur):
    """Generate all tables in the SQLite DB (dropping beforehand if present)."""
    cur.execute("DROP TABLE IF EXISTS misc_events")
    cur.execute("DROP TABLE IF EXISTS tax_allowance_components")
    cur.execute("DROP TABLE IF EXISTS valuation_balances")
    cur.execute("DROP TABLE IF EXISTS valuation_periods")

    cur.execute(
        """
        CREATE TABLE valuation_periods (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            period_label   TEXT    NOT NULL,
            calendar_year  INTEGER NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE valuation_balances (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id   INTEGER NOT NULL,
            amount      INTEGER NOT NULL,
            currency    TEXT    NOT NULL DEFAULT 'USD',
            is_adjusted INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (period_id) REFERENCES valuation_periods(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE tax_allowance_components (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id       INTEGER NOT NULL,
            component_name  TEXT    NOT NULL,
            component_amt   INTEGER NOT NULL,
            FOREIGN KEY (period_id) REFERENCES valuation_periods(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE misc_events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            event_date  TEXT NOT NULL,
            description TEXT NOT NULL
        )
        """
    )


def seed_core_data(cur):
    """Insert periods & balances required for the task plus distractors."""
    # Required periods (the ones the final answer depends on)
    periods = [
        ("balance at may 31 2014", 2014),
        ("balance at may 31 2015", 2015),
        ("balance at may 31 2016", 2016),
        ("balance at december 31 2016", 2016),
        ("balance at december 31 2017", 2017),

        # Distractor periods with similar wording
        ("balance at april 30 2014", 2014),
        ("balance at june 30 2015", 2015),
        ("balance at march 31 2017", 2017),
    ]

    cur.executemany(
        "INSERT INTO valuation_periods (period_label, calendar_year) VALUES (?, ?);",
        periods,
    )

    # Retrieve period IDs to use as FK
    cur.execute("SELECT id, period_label FROM valuation_periods;")
    id_lookup = {label: pid for pid, label in cur.fetchall()}

    # Valuation balances
    balances = [
        # True values needed for the final computation (is_adjusted = 0)
        (id_lookup["balance at may 31 2014"],  -7199, "USD", 0),
        (id_lookup["balance at may 31 2015"],  -3823, "USD", 0),

        # Other real but unrelated balances
        (id_lookup["balance at may 31 2016"], -15119, "USD", 0),
        (id_lookup["balance at december 31 2016"], -16611, "USD", 0),
        (id_lookup["balance at december 31 2017"], -16550, "USD", 0),

        # Distractor balances – different dates or adjusted values
        (id_lookup["balance at april 30 2014"],  -8100, "USD", 0),
        (id_lookup["balance at june 30 2015"],   -4000, "USD", 0),
        (id_lookup["balance at march 31 2017"],  -16000, "USD", 1),  # adjusted row (should be ignored)
    ]

    cur.executemany(
        "INSERT INTO valuation_balances (period_id, amount, currency, is_adjusted) VALUES (?, ?, ?, ?);",
        balances,
    )

    # Seed irrelevant component data for each period (noise only)
    component_names = [
        "foreign NOL carryforward",
        "domestic NOL carryforward",
        "capital loss carryforward",
        "state credit carryforward",
    ]
    component_rows = []
    for period_id in id_lookup.values():
        for comp in component_names:
            component_rows.append(
                (period_id, comp, random.randint(-8000, 8000))
            )
    cur.executemany(
        "INSERT INTO tax_allowance_components (period_id, component_name, component_amt) VALUES (?, ?, ?);",
        component_rows,
    )

    # Insert some completely irrelevant events to add more tables & rows
    misc = [
        ("2015-02-01", "Minor accounting policy change"),
        ("2016-09-15", "ERP system migration"),
        ("2017-07-04", "International subsidiary re-structuring"),
    ]
    cur.executemany(
        "INSERT INTO misc_events (event_date, description) VALUES (?, ?);",
        misc,
    )


def create_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)
    seed_core_data(cur)

    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)

    print(f"Augmented synthetic finance DB created at {db_path.resolve()}")
