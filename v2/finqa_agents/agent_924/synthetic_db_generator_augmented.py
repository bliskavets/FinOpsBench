import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script creates a richer synthetic finance database than the minimal one
used in the first part of the exercise.  The additional complexity comes from
breaking the information needed to solve the task across several related
entities and adding a variety of distracting data that are *not* required to
answer the question.

Schema (SQLite)
===============
1. years_net_income
   ----------------
   year INTEGER PRIMARY KEY            -- Fiscal year (e.g. 2011)
   net_income_millions REAL NOT NULL   -- Reported net‐income for the year

2. events
   -------
   event_id   INTEGER PRIMARY KEY AUTOINCREMENT
   year       INTEGER NOT NULL                  -- Year in which the event
                                                 -- occurred (FK style link)
   name       TEXT    NOT NULL                  -- Human-readable name
   category   TEXT    NOT NULL                  -- e.g. "tax", "ops", etc.

3. event_impacts
   -------------
   impact_id        INTEGER PRIMARY KEY AUTOINCREMENT
   event_id         INTEGER NOT NULL           -- FK → events.event_id
   impact_type      TEXT    NOT NULL           -- e.g. "income_tax_benefit",
                                                --      "regulatory_charge"
   amount_millions  REAL    NOT NULL           -- Signed impact amount

To find the *income-tax benefit* for 2011 an agent must:
   • locate the relevant event in `events` (the IRS MTM settlement), then
   • query `event_impacts` for the row where impact_type = 'income_tax_benefit'.

To calculate the *increase in net income* for 2011 an agent must:
   • retrieve net-income figures for both 2011 and 2010 from `years_net_income`,
     then compute the delta.

Finally, the desired ratio is:
     (income_tax_benefit_2011) / (net_income_2011 − net_income_2010)

The database also contains additional events, impact rows, and yearly figures
that are irrelevant to the task, thereby lengthening potential reasoning paths.
"""

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _exec_many(cur: sqlite3.Cursor, sql: str, rows: List[Tuple]):
    """Small helper to execute a parameterised INSERT many times."""
    cur.executemany(sql, rows)


# ---------------------------------------------------------------------------
# Main generation routine
# ---------------------------------------------------------------------------

def generate_augmented_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing objects for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS event_impacts;
        DROP TABLE IF EXISTS events;
        DROP TABLE IF EXISTS years_net_income;
        """
    )

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE years_net_income (
            year                INTEGER PRIMARY KEY,
            net_income_millions REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE events (
            event_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year       INTEGER NOT NULL,
            name       TEXT    NOT NULL,
            category   TEXT    NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE event_impacts (
            impact_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id         INTEGER NOT NULL,
            impact_type      TEXT    NOT NULL,
            amount_millions  REAL    NOT NULL,
            FOREIGN KEY(event_id) REFERENCES events(event_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate years_net_income (synthetic figures but consistent with
    # the narrative: 2011 − 2010 = 242.5)
    # ------------------------------------------------------------------
    yearly_net_income = [
        (2009,  950.0),
        (2010, 1000.0),
        (2011, 1242.5),   # So that 2011 – 2010 = 242.5
        (2012, 1100.0),
        (2013, 1300.0),
    ]
    _exec_many(cur, "INSERT INTO years_net_income (year, net_income_millions) VALUES (?, ?);", yearly_net_income)

    # ------------------------------------------------------------------
    # Populate events table
    # ------------------------------------------------------------------
    events = [
        (2011, "IRS mark-to-market settlement", "tax"),          # <-- relevant
        (2011, "Formula rate plan adjustment", "regulatory"),   # noise
        (2010, "Hurricane restoration costs", "operations"),   # noise
        (2012, "Plant decommissioning", "operations"),         # noise
        (2013, "Corporate restructuring", "strategic"),        # noise
    ]
    _exec_many(cur, "INSERT INTO events (year, name, category) VALUES (?, ?, ?);", events)

    # Grab the event_id for the IRS settlement we just inserted so we can link
    cur.execute(
        "SELECT event_id FROM events WHERE year = 2011 AND name = ? LIMIT 1;",
        ("IRS mark-to-market settlement",),
    )
    settlement_event_id = cur.fetchone()[0]

    # ------------------------------------------------------------------
    # Populate event_impacts
    # ------------------------------------------------------------------
    impacts = [
        # Relevant impacts for the IRS settlement
        (settlement_event_id, "income_tax_benefit",  422.0),
        (settlement_event_id, "regulatory_charge",  -199.0),

        # Miscellaneous impacts to add distractors
        (settlement_event_id, "professional_fees",    -5.0),
        (settlement_event_id, "other",                 1.5),

        # Impacts for unrelated events
        # Formula rate plan adjustment (grab event_id on-the-fly)
        (cur.execute("SELECT event_id FROM events WHERE name = ?;", ("Formula rate plan adjustment",)).fetchone()[0],
         "rate_increase", 32.5),

        (cur.execute("SELECT event_id FROM events WHERE name = ?;", ("Hurricane restoration costs",)).fetchone()[0],
         "repair_costs", -150.0),
    ]
    _exec_many(cur, "INSERT INTO event_impacts (event_id, impact_type, amount_millions) VALUES (?, ?, ?);", impacts)

    # ------------------------------------------------------------------
    # Finalise
    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    generate_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
