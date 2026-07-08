import argparse
import random
import sqlite3
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py
-----------------------------------
This script creates a *richer* SQLite database than the minimal one produced in
step-2.  The goal is to increase schema complexity and add distracting data
while **preserving** a clean retrieval path to the information required to
answer the question:

    "what was the percentage cumulative total return for apple inc . for the five year period ended september 2018?"

Key ideas for augmentation:

1. We replace the simplistic `companies / performance` layout with a small
   relational model consisting of three main tables:

      entities(id, name, category)
      investment_series(id, entity_id, description, base_date_label)
      snapshots(id, series_id, date_label, value)

   •  `entities.category` can be "company", "index", etc.
   •  Each *entity* can have *multiple* investment_series (e.g. 3-year, 5-year,
      10-year).  Only one of them (Apple 5-year, base Sept-2013) is relevant to
      the task; the rest are noise.

2. A handful of additional tables (dividends, analyst_ratings, earnings) are
   created and populated with random data to mislead naïve exploration.

3. Extra entities and series are inserted so that an agent must still identify
   the correct series and snapshots among many candidates.

Despite the additional complexity, the *truth* needed for the answer remains
intact:

    Apple Inc. – series description = "5Y TSR (base 2013)" – snapshots
        sept-2013 : 100
        sept-2018 : 359  ( => 259 % cumulative return )

The helper tools provided later will abstract the labyrinth and expose a clean
interface.
"""

###############################################################################
# Schema helpers
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop tables if they exist (for idempotency during development)
    cur.executescript(
        """
        DROP TABLE IF EXISTS dividends;
        DROP TABLE IF EXISTS earnings;
        DROP TABLE IF EXISTS analyst_ratings;
        DROP TABLE IF EXISTS snapshots;
        DROP TABLE IF EXISTS investment_series;
        DROP TABLE IF EXISTS entities;
        """
    )

    # Core tables ------------------------------------------------------------
    cur.execute(
        """CREATE TABLE entities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL        -- e.g. 'company', 'index'
            )"""
    )

    cur.execute(
        """CREATE TABLE investment_series (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entity_id INTEGER NOT NULL,
                description TEXT NOT NULL,   -- human friendly, e.g. '5Y TSR (base 2013)'
                base_date_label TEXT NOT NULL,
                FOREIGN KEY(entity_id) REFERENCES entities(id)
            )"""
    )

    cur.execute(
        """CREATE TABLE snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                series_id INTEGER NOT NULL,
                date_label TEXT NOT NULL,   -- e.g. 'september2018'
                value REAL NOT NULL,
                FOREIGN KEY(series_id) REFERENCES investment_series(id)
            )"""
    )

    # Distraction tables -----------------------------------------------------
    cur.execute(
        """CREATE TABLE dividends (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entity_id INTEGER,
                ex_date TEXT,
                amount REAL,
                FOREIGN KEY(entity_id) REFERENCES entities(id)
            )"""
    )

    cur.execute(
        """CREATE TABLE earnings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entity_id INTEGER,
                period TEXT,
                eps REAL,
                revenue REAL,
                FOREIGN KEY(entity_id) REFERENCES entities(id)
            )"""
    )

    cur.execute(
        """CREATE TABLE analyst_ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entity_id INTEGER,
                as_of TEXT,
                rating TEXT,
                price_target REAL,
                FOREIGN KEY(entity_id) REFERENCES entities(id)
            )"""
    )

    conn.commit()

###############################################################################
# Data population
###############################################################################

# Canonical values for the main entities appearing in the scenario
SCENARIO_SERIES = {
    "apple inc .": {
        "description": "5Y TSR (base 2013)",
        "base": "september2013",
        "values": {
            "september2013": 100,
            "september2014": 149,
            "september2015": 173,
            "september2016": 174,
            "september2017": 242,
            "september2018": 359,
        },
    },
    "s&p 500 index": {
        "description": "5Y TSR (base 2013)",
        "base": "september2013",
        "values": {
            "september2013": 100,
            "september2014": 120,
            "september2015": 119,
            "september2016": 137,
            "september2017": 163,
            "september2018": 192,
        },
    },
    "s&p information technology index": {
        "description": "5Y TSR (base 2013)",
        "base": "september2013",
        "values": {
            "september2013": 100,
            "september2014": 129,
            "september2015": 132,
            "september2016": 162,
            "september2017": 209,
            "september2018": 275,
        },
    },
    "dow jones u.s . technology supersector index": {
        "description": "5Y TSR (base 2013)",
        "base": "september2013",
        "values": {
            "september2013": 100,
            "september2014": 130,
            "september2015": 130,
            "september2016": 159,
            "september2017": 203,
            "september2018": 266,
        },
    },
}

# Some additional entities to act as distractors
DISTRACTOR_ENTITIES = [
    "microsoft corporation",
    "tesla inc.",
    "alphabet inc.",
    "nasdaq composite index",
    "russell 2000 index",
]

def populate_distraction_tables(conn: sqlite3.Connection, entity_ids):
    cur = conn.cursor()

    # Populate dividends with random quarterly data for each company entity
    for e_id in entity_ids.values():
        for i in range(8):  # 8 quarters
            ex_date = (datetime(2017, 1, 1) + timedelta(days=i * 90)).strftime("%Y-%m-%d")
            amount = round(random.uniform(0.1, 2.0), 2)
            cur.execute(
                "INSERT INTO dividends(entity_id, ex_date, amount) VALUES (?,?,?)",
                (e_id, ex_date, amount),
            )

    # Populate earnings
    for e_id in entity_ids.values():
        for yr in range(2016, 2019):
            period = f"Q{random.randint(1,4)} {yr}"
            eps = round(random.uniform(-2.0, 10.0), 2)
            revenue = round(random.uniform(1e4, 2e5), 2)
            cur.execute(
                "INSERT INTO earnings(entity_id, period, eps, revenue) VALUES (?,?,?,?)",
                (e_id, period, eps, revenue),
            )

    # Analyst ratings
    ratings = ["Buy", "Hold", "Sell"]
    for e_id in entity_ids.values():
        for _ in range(3):
            as_of = datetime.now().strftime("%Y-%m-%d")
            rating = random.choice(ratings)
            price_target = round(random.uniform(50, 500), 2)
            cur.execute(
                "INSERT INTO analyst_ratings(entity_id, as_of, rating, price_target) VALUES (?,?,?,?)",
                (e_id, as_of, rating, price_target),
            )

    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    entity_ids = {}

    # Insert scenario entities first (companies and indices)
    for name in SCENARIO_SERIES.keys():
        cur.execute("INSERT INTO entities(name, category) VALUES (?,?)", (name, "company" if "inc" in name else "index"))
        entity_ids[name] = cur.lastrowid

    # Insert distractor entities
    for name in DISTRACTOR_ENTITIES:
        cur.execute("INSERT INTO entities(name, category) VALUES (?,?)", (name, "company" if "inc" in name else "index"))
        entity_ids[name] = cur.lastrowid

    # Add *multiple* series for each entity: 5Y (relevant), 3Y (noise)
    for entity_name, spec in SCENARIO_SERIES.items():
        # Relevant 5-year series ------------------------------------------------
        cur.execute(
            "INSERT INTO investment_series(entity_id, description, base_date_label) VALUES (?,?,?)",
            (entity_ids[entity_name], spec["description"], spec["base"]),
        )
        series_id = cur.lastrowid

        # Insert snapshots for the relevant series
        for date_lbl, val in spec["values"].items():
            cur.execute(
                "INSERT INTO snapshots(series_id, date_label, value) VALUES (?,?,?)",
                (series_id, date_lbl, val),
            )

        # Noise: create an unrelated 3-year series starting 2015 ----------------
        cur.execute(
            "INSERT INTO investment_series(entity_id, description, base_date_label) VALUES (?,?,?)",
            (entity_ids[entity_name], "3Y TSR (base 2015)", "september2015"),
        )
        noise_series_id = cur.lastrowid
        base_val = 100
        # generate simple synthetic growth
        for yr in range(2015, 2019):
            label = f"september{yr}"
            val = base_val * (1 + 0.15 * (yr - 2015))
            cur.execute(
                "INSERT INTO snapshots(series_id, date_label, value) VALUES (?,?,?)",
                (noise_series_id, label, val),
            )

    # Insert totally irrelevant entities' series (full noise) -----------------
    for name in DISTRACTOR_ENTITIES:
        # only one series each
        cur.execute(
            "INSERT INTO investment_series(entity_id, description, base_date_label) VALUES (?,?,?)",
            (entity_ids[name], "5Y TSR (base 2013)", "september2013"),
        )
        s_id = cur.lastrowid
        base_val = 100
        for yr in range(2013, 2019):
            label = f"september{yr}"
            growth = random.uniform(0.8, 2.5)  # very random factor
            value = round(base_val * growth ** (yr - 2013), 1)
            cur.execute(
                "INSERT INTO snapshots(series_id, date_label, value) VALUES (?,?,?)",
                (s_id, label, value),
            )

    conn.commit()

    # Populate auxiliary distraction tables ----------------------------------
    populate_distraction_tables(conn, entity_ids)

###############################################################################
# Main entry point
###############################################################################

def main(output_path: str):
    conn = sqlite3.connect(output_path)
    create_schema(conn)
    populate_core_data(conn)
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be saved.",
    )

    args = parser.parse_args()
    main(args.output)
