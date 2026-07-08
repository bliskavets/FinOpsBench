import argparse
import sqlite3
from pathlib import Path
import random

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* generator builds a richer finance-oriented SQLite database
that intentionally introduces additional entities, attributes and years so
that the retrieval pathway toward the correct answer is less direct than in
its minimal predecessor.

Schema overview (⇢ means foreign-key reference)
==========================================================================
1. divisions
   • division_id   INTEGER  PRIMARY KEY AUTOINCREMENT
   • name          TEXT     UNIQUE           -- e.g. "mainline", "regional"

2. expenses
   • division_id   INTEGER  ⇢ divisions.division_id
   • fiscal_year   INTEGER
   • component     TEXT                        -- e.g. "fuel", "labour"
   • amount_musd   REAL                        -- value in millions USD
   PRIMARY KEY (division_id, fiscal_year, component)

3. fuel_consumption
   • division_id   INTEGER  ⇢ divisions.division_id
   • fiscal_year   INTEGER
   • gallons_mm    INTEGER                     -- gallons (millions)
   • avg_price     REAL                        -- USD per gallon
   PRIMARY KEY (division_id, fiscal_year)

4. sensitivity_scenarios
   • scenario_id   INTEGER  PRIMARY KEY AUTOINCREMENT
   • fiscal_year   INTEGER
   • name         TEXT                        -- human label, may not be unique

5. sensitivity_impacts
   • scenario_id   INTEGER  ⇢ sensitivity_scenarios.scenario_id
   • unit          TEXT                        -- e.g. "1 cent/gal"
   • impact_musd   REAL                        -- millions USD
   PRIMARY KEY (scenario_id, unit)

Populated data that *matter* for the answer
------------------------------------------
• mainline division’s fuel expense for 2015  →  6,226 M USD
• sensitivity for 2016 … +1 cent/gal        →     44 M USD

We also inject plenty of irrelevant rows (other divisions, other expense
components, other years, other sensitivity scenarios) to act as distractors.
"""

###############################################################################
# Helpers
###############################################################################

def _make_tables(cur: sqlite3.Cursor):
    cur.execute("DROP TABLE IF EXISTS sensitivity_impacts;")
    cur.execute("DROP TABLE IF EXISTS sensitivity_scenarios;")
    cur.execute("DROP TABLE IF EXISTS fuel_consumption;")
    cur.execute("DROP TABLE IF EXISTS expenses;")
    cur.execute("DROP TABLE IF EXISTS divisions;")

    cur.execute(
        """
        CREATE TABLE divisions(
            division_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE expenses(
            division_id INTEGER,
            fiscal_year INTEGER,
            component   TEXT,
            amount_musd REAL,
            PRIMARY KEY (division_id, fiscal_year, component),
            FOREIGN KEY (division_id) REFERENCES divisions(division_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fuel_consumption(
            division_id  INTEGER,
            fiscal_year  INTEGER,
            gallons_mm   INTEGER,
            avg_price    REAL,
            PRIMARY KEY (division_id, fiscal_year),
            FOREIGN KEY (division_id) REFERENCES divisions(division_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE sensitivity_scenarios(
            scenario_id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER,
            name        TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE sensitivity_impacts(
            scenario_id INTEGER,
            unit        TEXT,
            impact_musd REAL,
            PRIMARY KEY (scenario_id, unit),
            FOREIGN KEY (scenario_id) REFERENCES sensitivity_scenarios(scenario_id)
        );
        """
    )


def _insert_core_data(cur: sqlite3.Cursor):
    # ------------------------------------------------------------------
    # Divisions
    # ------------------------------------------------------------------
    divisions = ["mainline", "regional", "cargo"]
    for div in divisions:
        cur.execute("INSERT INTO divisions(name) VALUES (?);", (div,))

    cur.execute("SELECT division_id, name FROM divisions;")
    div_map = {name: did for did, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Expenses  (include many distractor rows)
    # ------------------------------------------------------------------
    def random_musd(base):
        return round(base * random.uniform(0.9, 1.3), 2)

    rows = []
    for year in (2014, 2015, 2016, 2017):
        # mainline fuel — we override 2015 with the *true* value later
        rows.append((div_map["mainline"], year, "fuel", random_musd(6000)))
        rows.append((div_map["mainline"], year, "labour", random_musd(8000)))
        rows.append((div_map["regional"], year, "fuel", random_musd(1200)))
        rows.append((div_map["cargo"], year, "fuel", random_musd(900)))

    # Replace the critical datum with its accurate value
    rows.append((div_map["mainline"], 2015, "fuel", 6226.0))

    cur.executemany("INSERT OR REPLACE INTO expenses VALUES (?,?,?,?);", rows)

    # ------------------------------------------------------------------
    # Fuel-consumption stats (pure noise for this task)
    # ------------------------------------------------------------------
    fc_rows = []
    for year in (2014, 2015, 2016, 2017):
        for div in divisions:
            gallons = random.randint(3000, 3800)
            price = round(random.uniform(1.3, 3.1), 2)
            fc_rows.append((div_map[div], year, gallons, price))
    cur.executemany("INSERT INTO fuel_consumption VALUES (?,?,?,?);", fc_rows)

    # ------------------------------------------------------------------
    # Sensitivity scenarios & impacts
    # ------------------------------------------------------------------
    # Helper to add a scenario together with its impacts
    def add_scenario(year: int, name: str, impacts):
        cur.execute("INSERT INTO sensitivity_scenarios(fiscal_year, name) VALUES (?,?);", (year, name))
        scenario_id = cur.lastrowid
        cur.executemany(
            "INSERT INTO sensitivity_impacts VALUES (?,?,?);",
            [(scenario_id, unit, impact) for unit, impact in impacts],
        )

    # The *critical* scenario (2016, +1 cent/gal)   →  44 M USD
    add_scenario(
        2016,
        "Jet-fuel price increase",
        [
            ("1 cent/gal", 44.0),  # needed value
            ("10 cent/gal", 440.0),
            ("1%", 92.0),
        ],
    )

    # Additional noise
    add_scenario(2015, "Jet-fuel price increase", [("1 cent/gal", 46.0)])
    add_scenario(2016, "Labour cost escalation", [("1%", 85.0)])
    add_scenario(2017, "Jet-fuel price increase", [("1 cent/gal", 47.0)])


def build_database(db_path: Path):
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    _make_tables(cur)
    _insert_core_data(cur)
    con.commit()
    con.close()


###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written"
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)
    print(f"[augmented-db-generator] Database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
