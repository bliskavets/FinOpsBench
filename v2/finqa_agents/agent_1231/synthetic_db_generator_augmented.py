import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* version of the synthetic-database generator builds a
richer schema than the minimal one used in the first part of the task in
order to increase the reasoning depth required from an agent.

Schema overview (star-schema-ish):

• award_types
    id           INTEGER  PRIMARY KEY
    code         TEXT     – short code such as "RSU", "OPT"
    description  TEXT

• awards  (one row per grant)
    id              INTEGER  PRIMARY KEY
    award_type_id   INTEGER  FK→award_types(id)
    grant_name      TEXT      – free-form label (e.g., "IPO Grant 2013")
    grant_date      TEXT      – ISO date string
    total_units     INTEGER   – number of units granted in this grant
    FOREIGN KEY(award_type_id) REFERENCES award_types(id)

• award_prices  (can hold multiple price flavours for the same grant)
    id          INTEGER  PRIMARY KEY
    award_id    INTEGER  FK→awards(id)
    price_type  TEXT      – e.g., "grant_date_fair_value", "strike_price"
    price       REAL
    FOREIGN KEY(award_id) REFERENCES awards(id)

• vesting_events   (noise – NOT required for the final answer)
    id          INTEGER PRIMARY KEY
    award_id    INTEGER
    event_date  TEXT
    vested_units INTEGER

The answer can still be derived, but only by:
1. Identifying the RSU award_type, then
2. Locating the specific IPO RSU grant, then
3. Pulling its total_units, then
4. Finding the corresponding grant_date_fair_value in award_prices.

Additional, unrelated awards are inserted to act as red-herrings so that
agents must filter correctly rather than summing everything.
"""

# ---------------------------------------------------------------------------
# Helper functions to create synthetic (but irrelevant) noise data
# ---------------------------------------------------------------------------

def random_date(start: date, end: date) -> str:
    """Return a random ISO-formatted date between *start* and *end*."""
    delta_days = (end - start).days
    rand_days = random.randint(0, delta_days)
    return (start + timedelta(days=rand_days)).isoformat()


def seed_irrelevant_data(cur):
    """Populate the DB with extra award types and grants that are *not* needed
    for answering the target question.  This increases the search space.
    """
    # Insert additional award types besides RSU
    extra_types = [
        ("OPT", "Service-based stock options"),
        ("PSU", "Performance stock units"),
        ("SAR", "Stock appreciation rights"),
    ]
    for code, desc in extra_types:
        cur.execute("INSERT INTO award_types (code, description) VALUES (?, ?)", (code, desc))

    # Create a few random grants for each extra type
    cur.execute("SELECT id, code FROM award_types WHERE code IN ('OPT','PSU','SAR')")
    rows = cur.fetchall()

    for at_id, code in rows:
        for _ in range(random.randint(2, 4)):
            grant_name = f"{code} Grant {random.randint(2012, 2015)}-{random.randint(1,99)}"
            grant_date = random_date(date(2012, 1, 1), date(2015, 12, 31))
            total_units = random.randint(10_000, 1_000_000)
            cur.execute(
                "INSERT INTO awards (award_type_id, grant_name, grant_date, total_units) VALUES (?,?,?,?)",
                (at_id, grant_name, grant_date, total_units),
            )
            award_id = cur.lastrowid

            # Insert a (mostly useless for the answer) price record.
            fake_price = round(random.uniform(3.0, 45.0), 2)
            cur.execute(
                "INSERT INTO award_prices (award_id, price_type, price) VALUES (?,?,?)",
                (award_id, "grant_date_fair_value", fake_price),
            )

            # Insert a few vesting events (noise only)
            for _ in range(random.randint(1, 3)):
                vest_date = random_date(date.fromisoformat(grant_date), date(2020, 12, 31))
                vested_units = random.randint(1_000, total_units // 2)
                cur.execute(
                    "INSERT INTO vesting_events (award_id, event_date, vested_units) VALUES (?,?,?)",
                    (award_id, vest_date, vested_units),
                )

# ---------------------------------------------------------------------------
# Core DB builder
# ---------------------------------------------------------------------------

def create_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop old schema if it exists
    cur.executescript(
        """
        DROP TABLE IF EXISTS vesting_events;
        DROP TABLE IF EXISTS award_prices;
        DROP TABLE IF EXISTS awards;
        DROP TABLE IF EXISTS award_types;
        """
    )

    # Create fresh schema
    cur.executescript(
        """
        CREATE TABLE award_types (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE awards (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            award_type_id   INTEGER NOT NULL,
            grant_name      TEXT NOT NULL,
            grant_date      TEXT NOT NULL,
            total_units     INTEGER NOT NULL,
            FOREIGN KEY (award_type_id) REFERENCES award_types(id)
        );

        CREATE TABLE award_prices (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            award_id    INTEGER NOT NULL,
            price_type  TEXT NOT NULL,
            price       REAL NOT NULL,
            FOREIGN KEY (award_id) REFERENCES awards(id)
        );

        CREATE TABLE vesting_events (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            award_id      INTEGER NOT NULL,
            event_date    TEXT NOT NULL,
            vested_units  INTEGER NOT NULL,
            FOREIGN KEY (award_id) REFERENCES awards(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # STEP 1 – Insert the *real* RSU data required to compute the answer.
    # ------------------------------------------------------------------
    cur.execute("INSERT INTO award_types (code, description) VALUES (?, ?)", ("RSU", "Restricted Stock Units"))
    rsu_type_id = cur.lastrowid

    # Single grant corresponding to the IPO RSU grant described in the
    # scenario.  The exact grant_date is not relevant for the answer, but
    # we store a plausible one.
    cur.execute(
        "INSERT INTO awards (award_type_id, grant_name, grant_date, total_units) VALUES (?,?,?,?)",
        (
            rsu_type_id,
            "IPO RSU Grant 2013",
            "2013-06-27",  # IPO pricing date for narrative realism
            1_416_543,
        ),
    )
    rsu_award_id = cur.lastrowid

    # Insert the weighted-average grant-date fair value per unit for this grant.
    cur.execute(
        "INSERT INTO award_prices (award_id, price_type, price) VALUES (?,?,?)",
        (rsu_award_id, "grant_date_fair_value", 17.03),
    )

    # Some vesting events for RSUs (noise only; cliffs after 4 years)
    cliff_date = date(2017, 6, 27)
    cur.execute(
        "INSERT INTO vesting_events (award_id, event_date, vested_units) VALUES (?,?,?)",
        (rsu_award_id, cliff_date.isoformat(), 1_416_543),
    )

    # ------------------------------------------------------------------
    # STEP 2 – Insert *irrelevant* awards to act as distractors.
    # ------------------------------------------------------------------
    seed_irrelevant_data(cur)

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created"
    )
    args = parser.parse_args()
    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_db(db_path)


if __name__ == "__main__":
    main()
