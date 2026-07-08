import argparse
import os
import random
import sqlite3
from datetime import date, timedelta


###############################################################################
# Synthetic – augmented – database generator
#
# The goal of this augmented version is to provide the *same* critical facts
# that are required to answer the question while enlarging the schema with
# additional tables / rows that are *not* required, so that an agent is forced
# to identify the correct information through several hops.
###############################################################################


def _ensure_parent_dir(path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop existing objects so the generator is idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS equity_events;
        DROP TABLE IF EXISTS share_balances;
        DROP TABLE IF EXISTS share_classes;
        """
    )

    cur.executescript(
        """
        -- Master table with one row per share class.
        CREATE TABLE share_classes (
            id                INTEGER PRIMARY KEY,
            name              TEXT NOT NULL UNIQUE,
            has_voting_rights INTEGER NOT NULL DEFAULT 1,
            has_economic_rights INTEGER NOT NULL DEFAULT 1
        );

        -- Point-in-time balances per year (year-end).
        CREATE TABLE share_balances (
            id              INTEGER PRIMARY KEY,
            share_class_id  INTEGER NOT NULL,
            year            INTEGER NOT NULL,
            balance         INTEGER NOT NULL,
            FOREIGN KEY (share_class_id) REFERENCES share_classes(id)
        );

        -- Event log of equity changes (NOT required for answering but adds noise).
        CREATE TABLE equity_events (
            id              INTEGER PRIMARY KEY,
            share_class_id  INTEGER NOT NULL,
            event_type      TEXT NOT NULL,
            event_date      TEXT NOT NULL,
            shares_delta    INTEGER NOT NULL,
            FOREIGN KEY (share_class_id) REFERENCES share_classes(id)
        );
        """
    )
    conn.commit()


def _populate_share_classes(conn: sqlite3.Connection) -> dict:
    """Insert the share classes. Return mapping name -> id."""
    classes = [
        ("Class A", 1, 1),  # has voting + economic rights
        ("Class B", 1, 0),  # only voting rights (per scenario)
        ("Preferred", 0, 1),
        ("Treasury", 0, 0),
    ]
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO share_classes (name, has_voting_rights, has_economic_rights) VALUES (?, ?, ?)",
        classes,
    )
    conn.commit()

    # Build mapping
    cur.execute("SELECT id, name FROM share_classes")
    return {row[1]: row[0] for row in cur.fetchall()}


def _populate_balances(conn: sqlite3.Connection, class_ids: dict):
    """Insert year-end balances for several years including the one we care about (2017)."""
    balances = []

    # Populate multiple years to add distraction
    years = [2015, 2016, 2017, 2018, 2019]

    # Class-A & Class-B realistic figures (only 2016/2017 are factual)
    figures = {
        2015: (180000, 200000),
        2016: (2014, 2014),
        2017: (422208, 706985),  # <-- real numbers that matter
        2018: (420000, 705000),
        2019: (418500, 702000),
    }

    for yr in years:
        a_val, b_val = figures.get(yr, (0, 0))
        balances.append((class_ids["Class A"], yr, a_val))
        balances.append((class_ids["Class B"], yr, b_val))

        # Populate extra share classes with random values (noise)
        balances.append((class_ids["Preferred"], yr, random.randint(1000, 5000)))
        balances.append((class_ids["Treasury"], yr, random.randint(0, 10000)))

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO share_balances (share_class_id, year, balance) VALUES (?, ?, ?)",
        balances,
    )
    conn.commit()


def _populate_equity_events(conn: sqlite3.Connection, class_ids: dict):
    """Insert a lot of random equity events that are *not* required for the answer."""
    event_types = [
        "RSU Vesting",
        "Option Exercise",
        "Stock Repurchase",
        "Public Offering",
    ]
    cur = conn.cursor()
    base_date = date(2016, 1, 1)

    # Generate a modest amount of synthetic noise
    for _ in range(150):
        sc_id = random.choice(list(class_ids.values()))
        evt_type = random.choice(event_types)
        evt_date = base_date + timedelta(days=random.randint(0, 1460))  # four-year span
        delta = random.randint(-20000, 20000)
        cur.execute(
            "INSERT INTO equity_events (share_class_id, event_type, event_date, shares_delta) VALUES (?, ?, ?, ?)",
            (sc_id, evt_type, evt_date.isoformat(), delta),
        )
    conn.commit()


def create_augmented_database(db_path: str):
    _ensure_parent_dir(db_path)
    conn = sqlite3.connect(db_path)

    _create_schema(conn)
    class_ids = _populate_share_classes(conn)
    _populate_balances(conn, class_ids)
    _populate_equity_events(conn, class_ids)

    conn.close()


###############################################################################
# Entry point
###############################################################################


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite database for the financial scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
