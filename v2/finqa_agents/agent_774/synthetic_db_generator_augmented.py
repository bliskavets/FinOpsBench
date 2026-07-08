import argparse
import sqlite3
import os
import random
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py
===================================
This augmented generator builds a **richer** sqlite database that contains the
same critical facts required to compute the 2007 net change in unrecognised tax
benefits, **plus** a host of additional tables and rows whose presence is meant
to distract a less–than–careful agent.

Key augmentations compared with the minimal version:
1.  Additional fiscal years (2004‒2010) with randomly-generated balances.
2.  Quarterly snapshots that must be **aggregated** to reconcile to the
    year-end figures (but which are *not* necessary to answer the target
    question).
3.  Movement “categories” and a many-to-many link table, again unnecessary for
    the direct computation but useful red-herrings.
4.  An entirely unrelated table (stock_repurchases) that mirrors another part
    of the footnote in the scenario to further increase noise.

Despite the extra complexity, the **truthful** data for 2006 and 2007 balances
and movements are preserved exactly so that the correct answer (3 956) remains
reachable.
"""

DB_FILENAME = "synthetic_finance.db"

###############################################################################
# Helper functions                                                            #
###############################################################################

def random_date(start: datetime, end: datetime) -> str:
    """Return a random ISO-formatted date between *start* and *end*."""
    delta = end - start
    random_days = random.randint(0, delta.days)
    return (start + timedelta(days=random_days)).strftime("%Y-%m-%d")

###############################################################################
# Core builder                                                                #
###############################################################################

def build_db(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Drop existing objects for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS tax_benefit_balances;
        DROP TABLE IF EXISTS quarterly_tax_benefit_balances;
        DROP TABLE IF EXISTS tax_benefit_movements;
        DROP TABLE IF EXISTS movement_categories;
        DROP TABLE IF EXISTS tax_benefit_movement_categories;
        DROP TABLE IF EXISTS stock_repurchases;
        """
    )

    ###########################################################################
    # 1. Year-end balances                                                    #
    ###########################################################################
    cur.execute(
        """
        CREATE TABLE tax_benefit_balances (
            id           INTEGER PRIMARY KEY,
            date         TEXT    NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            balance      INTEGER NOT NULL, -- thousands of dollars
            source       TEXT    NOT NULL  -- e.g. '10-K', 'estimated', etc.
        );
        """
    )

    # True figures for 2006 & 2007 (in thousands)
    anchor_balances = [
        ("2006-12-31", 2006, 16453, "10-K"),
        ("2007-12-29", 2007, 20409, "10-K"),
    ]

    # Generate decoy balances for other years (2004-2010). Values are random
    # but plausible (between 10 000 and 30 000). For 2006/2007 we insert the
    # *true* numbers again so that a UNIQUE constraint does not fail later on.
    for year in range(2004, 2011):
        if year in (2006, 2007):
            continue  # already inserted
        fake_balance = random.randint(10000, 30000)
        date_str = f"{year}-12-31"
        anchor_balances.append((date_str, year, fake_balance, "estimated"))

    cur.executemany(
        "INSERT INTO tax_benefit_balances (date, fiscal_year, balance, source) VALUES (?,?,?,?);",
        anchor_balances,
    )

    ###########################################################################
    # 2. Quarterly snapshots (noise)                                          #
    ###########################################################################
    cur.execute(
        """
        CREATE TABLE quarterly_tax_benefit_balances (
            id           INTEGER PRIMARY KEY,
            fiscal_year  INTEGER NOT NULL,
            quarter      INTEGER CHECK(quarter BETWEEN 1 AND 4),
            balance      INTEGER NOT NULL  -- thousands
        );
        """
    )

    # Populate quarterly data for all years. These are fabricated to roughly
    # track the year-end values but are ultimately irrelevant to the answer.
    quarters_data = []
    random.seed(42)  # deterministic noise
    for row in anchor_balances:
        _, year, year_end_balance, _ = row
        # Simple model: quarter balances trend linearly towards year-end figure
        q1 = max(0, int(year_end_balance * random.uniform(0.6, 0.8)))
        q2 = max(0, int(year_end_balance * random.uniform(0.7, 0.9)))
        q3 = max(0, int(year_end_balance * random.uniform(0.8, 1.0)))
        q4 = year_end_balance  # equal to year-end
        quarters_data.extend([
            (year, 1, q1),
            (year, 2, q2),
            (year, 3, q3),
            (year, 4, q4),
        ])

    cur.executemany(
        "INSERT INTO quarterly_tax_benefit_balances (fiscal_year, quarter, balance) VALUES (?,?,?);",
        quarters_data,
    )

    ###########################################################################
    # 3. Movement tables                                                      #
    ###########################################################################
    cur.executescript(
        """
        CREATE TABLE tax_benefit_movements (
            id           INTEGER PRIMARY KEY,
            fiscal_year  INTEGER NOT NULL,
            description  TEXT    NOT NULL,
            amount       INTEGER NOT NULL  -- signed, thousands
        );

        CREATE TABLE movement_categories (
            id           INTEGER PRIMARY KEY,
            name         TEXT UNIQUE NOT NULL
        );

        CREATE TABLE tax_benefit_movement_categories (
            movement_id  INTEGER NOT NULL,
            category_id  INTEGER NOT NULL,
            FOREIGN KEY (movement_id) REFERENCES tax_benefit_movements(id),
            FOREIGN KEY (category_id) REFERENCES movement_categories(id)
        );
        """
    )

    # Categories (mostly red herrings)
    categories = ["Increase", "Decrease", "Settlement", "Statute Expiration", "Reclassification"]
    cur.executemany("INSERT INTO movement_categories (name) VALUES (?);", [(c,) for c in categories])

    # Helper to resolve category name → id
    def cat_id(name: str) -> int:
        row = cur.execute("SELECT id FROM movement_categories WHERE name = ?;", (name,)).fetchone()
        return row[0]

    # Canonical movements for 2007 – **true figures**
    true_movements_2007 = [
        (2007, "Gross increases related to prior period tax positions",  1279, "Increase"),
        (2007, "Gross decreases related to prior period tax positions", -1853, "Decrease"),
        (2007, "Gross increases related to current period tax positions", 5340, "Increase"),
        (2007, "Settlements",                                   -539, "Settlement"),
        (2007, "Expiration of statute of limitations",          -271, "Statute Expiration"),
    ]

    # Fabricate random movements for other years to add noise
    fake_movements = []
    for year in range(2004, 2011):
        if year == 2007:
            continue  # handled separately
        num_items = random.randint(3, 6)
        for _ in range(num_items):
            desc = f"Random movement {random.randint(1, 100)}"
            amt = random.randint(-2000, 2000)
            cat = random.choice(categories)
            fake_movements.append((year, desc, amt, cat))

    # Insert all movements
    all_movements = true_movements_2007 + fake_movements
    for fiscal_year, desc, amt, cat_name in all_movements:
        cur.execute(
            "INSERT INTO tax_benefit_movements (fiscal_year, description, amount) VALUES (?,?,?);",
            (fiscal_year, desc, amt),
        )
        movement_id = cur.lastrowid
        cur.execute(
            "INSERT INTO tax_benefit_movement_categories (movement_id, category_id) VALUES (?,?);",
            (movement_id, cat_id(cat_name)),
        )

    ###########################################################################
    # 4. Unrelated table (stock repurchases)                                  #
    ###########################################################################
    cur.execute(
        """
        CREATE TABLE stock_repurchases (
            id              INTEGER PRIMARY KEY,
            repurchase_date TEXT    NOT NULL,
            shares          INTEGER NOT NULL,
            cost            REAL    NOT NULL  -- millions of dollars
        );
        """
    )

    # Fabricate 100 rows of noise data
    repurchases = [
        (
            random_date(datetime(2005, 1, 1), datetime(2008, 12, 31)),
            random.randint(50, 10000),
            round(random.uniform(1.0, 350.0), 2),
        )
        for _ in range(100)
    ]
    cur.executemany(
        "INSERT INTO stock_repurchases (repurchase_date, shares, cost) VALUES (?,?,?);",
        repurchases,
    )

    conn.commit()

###############################################################################
# Entry-point                                                                 #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance sqlite database.")
    parser.add_argument(
        "--output",
        default=DB_FILENAME,
        help="Path where the sqlite database will be created.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Build the database
    with sqlite3.connect(args.output) as conn:
        build_db(conn)

    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()