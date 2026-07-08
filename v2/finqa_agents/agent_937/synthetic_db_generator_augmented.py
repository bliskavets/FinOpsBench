import argparse
import os
import random
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helper functions – schema definition
# ---------------------------------------------------------------------------

def create_tables(cur: sqlite3.Cursor):
    """Create a richer schema that offers multiple hops to the answer."""
    # 1) Stores the headline change for *net cash used in investing activities*
    #    for every year. We explicitly record the *direction* of the change so
    #    that an agent has to filter only *increases* (the question is about
    #    an "increase" in 2003) and ignore decreases.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS investing_activity_changes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            direction TEXT CHECK(direction IN ('increase','decrease')) NOT NULL,
            absolute_amount_million REAL NOT NULL
        );
        """
    )

    # 2) A catalogue of all possible *causes* that may drive those changes.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS causes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT  -- e.g. "cash-flow", "accounting", … (informational only)
        );
        """
    )

    # 3) Link table describing how much of a year's change is attributable to
    #    a specific cause.  Each link references the *headline* entry
    #    (investing_activity_changes.id) **and** the *cause* catalogue.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS change_breakdown (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            change_id INTEGER NOT NULL,
            cause_id INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            FOREIGN KEY(change_id) REFERENCES investing_activity_changes(id),
            FOREIGN KEY(cause_id)  REFERENCES causes(id)
        );
        """
    )

# ---------------------------------------------------------------------------
# Seed data – enough truth + a healthy amount of distractors
# ---------------------------------------------------------------------------

def _insert_headline_change(cur: sqlite3.Cursor, year: int, direction: str, amount: float) -> int:
    cur.execute(
        """
        INSERT INTO investing_activity_changes (year, direction, absolute_amount_million)
        VALUES (?, ?, ?)
        """,
        (year, direction, amount),
    )
    return cur.lastrowid


def _ensure_cause(cur: sqlite3.Cursor, name: str, category: str = None) -> int:
    cur.execute("SELECT id FROM causes WHERE name = ?", (name,))
    row = cur.fetchone()
    if row:
        return row[0]

    cur.execute(
        """
        INSERT INTO causes (name, category) VALUES (?, ?)
        """,
        (name, category),
    )
    return cur.lastrowid


def _insert_breakdown(cur: sqlite3.Cursor, change_id: int, cause_name: str, amount: float, category: str = None):
    cause_id = _ensure_cause(cur, cause_name, category)
    cur.execute(
        """
        INSERT INTO change_breakdown (change_id, cause_id, amount_million)
        VALUES (?, ?, ?)
        """,
        (change_id, cause_id, amount),
    )


def _add_noise_year(cur: sqlite3.Cursor, year: int):
    """Add a totally unrelated year filled with random breakdown rows."""
    direction = random.choice(["increase", "decrease"])
    headline_amount = round(random.uniform(20, 150), 1)
    change_id = _insert_headline_change(cur, year, direction, headline_amount)

    # Between 2 and 4 arbitrary causes for noise years
    for _ in range(random.randint(2, 4)):
        fake_cause = random.choice(
            [
                "sale of securities",
                "equipment disposal",
                "foreign exchange impact",
                "pension funding change",
                "affiliate loan settlement",
            ]
        )
        amount = round(random.uniform(5, headline_amount / 2), 1)
        _insert_breakdown(cur, change_id, fake_cause, amount, category="noise")


def populate_seed_data(cur: sqlite3.Cursor):
    """Insert *both* the essential facts and plenty of red-herrings."""

    # ----- Truthful data for 2003 (required to answer the question)
    change_2003_id = _insert_headline_change(cur, 2003, "increase", 88.1)

    # The two real drivers explicitly mentioned in the scenario
    _insert_breakdown(cur, change_2003_id, "construction expenditures", 57.4, category="capex")
    _insert_breakdown(
        cur,
        change_2003_id,
        "maturity of other temporary investments",
        38.4,
        category="investments",
    )

    # Add a *decoy* small driver that does not change the headline figure but
    # can distract an agent – it sums to the headline, so we keep amounts consistent.
    _insert_breakdown(cur, change_2003_id, "minor tooling upgrades", -7.7, category="capex")

    # ----- Truthful data for 2004 (makes DB look more realistic but irrelevant)
    change_2004_id = _insert_headline_change(cur, 2004, "decrease", 68.1)
    _insert_breakdown(cur, change_2004_id, "reduced transmission upgrades", -40.2, category="capex")
    _insert_breakdown(cur, change_2004_id, "customer support spend", -27.9, category="opex")

    # ----- Add several completely unrelated years as noise
    for noise_year in (2002, 2005, 2006):
        _add_noise_year(cur, noise_year)

# ---------------------------------------------------------------------------
# Entry-point script
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented SQLite database for the investing-activity scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created or replaced.",
    )
    args = parser.parse_args()

    # If a DB with that name already exists, wipe it to ensure deterministic runs
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # Build schema + seed data
    create_tables(cur)
    populate_seed_data(cur)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
