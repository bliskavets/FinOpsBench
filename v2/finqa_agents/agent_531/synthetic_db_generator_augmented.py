import argparse
import random
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Tuple

"""
Augmented synthetic-database generator
-------------------------------------
The augmented schema separates concerns into multiple tables in order to
introduce extra hops (joins) for retrieving the information an agent needs to
answer the question.
Tables created
==============
1. intangible_assets
   - asset_id     INTEGER PRIMARY KEY
   - asset_name   TEXT    UNIQUE
   - category     TEXT    (e.g. "technology", "marketing") – purely distractive

2. asset_useful_life
   - asset_id            INTEGER   (FK -> intangible_assets.asset_id)
   - fiscal_year         INTEGER
   - useful_life_years   INTEGER
   (A composite primary key (asset_id, fiscal_year) is enforced so there can be
   different useful lives across reporting periods.)

3. amortization_methods
   - method_id    INTEGER PRIMARY KEY
   - method_name  TEXT UNIQUE (e.g. "Straight-line", "Units of production")

4. asset_amortization_policy
   - asset_id    INTEGER  (FK -> intangible_assets.asset_id)
   - method_id   INTEGER  (FK -> amortization_methods.method_id)

5. impairment_charges  (completely irrelevant for this task – distraction)
   - charge_id     INTEGER PRIMARY KEY
   - asset_id      INTEGER
   - fiscal_year   INTEGER
   - charge_amount REAL

Only *purchased technology* contains the signal needed for the question.  A lot
of extra, irrelevant rows are inserted to increase the search space and to
provide opportunities for the agent to take a wrong path.
"""

def create_tables(cur: sqlite3.Cursor):
    cur.executescript(
        """
        DROP TABLE IF EXISTS impairment_charges;
        DROP TABLE IF EXISTS asset_amortization_policy;
        DROP TABLE IF EXISTS asset_useful_life;
        DROP TABLE IF EXISTS amortization_methods;
        DROP TABLE IF EXISTS intangible_assets;

        CREATE TABLE intangible_assets (
            asset_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_name TEXT UNIQUE NOT NULL,
            category   TEXT
        );

        CREATE TABLE asset_useful_life (
            asset_id           INTEGER NOT NULL,
            fiscal_year        INTEGER NOT NULL,
            useful_life_years  INTEGER NOT NULL,
            PRIMARY KEY (asset_id, fiscal_year),
            FOREIGN KEY (asset_id) REFERENCES intangible_assets(asset_id)
        );

        CREATE TABLE amortization_methods (
            method_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            method_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE asset_amortization_policy (
            asset_id  INTEGER NOT NULL,
            method_id INTEGER NOT NULL,
            PRIMARY KEY (asset_id),
            FOREIGN KEY (asset_id)  REFERENCES intangible_assets(asset_id),
            FOREIGN KEY (method_id) REFERENCES amortization_methods(method_id)
        );

        CREATE TABLE impairment_charges (
            charge_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id      INTEGER,
            fiscal_year   INTEGER,
            charge_amount REAL,
            FOREIGN KEY (asset_id) REFERENCES intangible_assets(asset_id)
        );
        """
    )


def insert_reference_data(cur: sqlite3.Cursor):
    # 1. Insert amortization methods
    methods = [
        ("Straight-line",),
        ("Units of production",),
        ("Sum-of-the-years'-digits",),
    ]
    cur.executemany("INSERT INTO amortization_methods(method_name) VALUES (?)", methods)

    # Helper to fetch a method_id by name
    def method_id(name: str) -> int:
        cur.execute("SELECT method_id FROM amortization_methods WHERE method_name = ?", (name,))
        return cur.fetchone()[0]

    # 2. Insert *signal* asset and a handful of *noise* assets
    assets: List[Tuple[str, str]] = [
        ("purchased technology", "technology"),
        ("customer contracts and relationships", "marketing"),
        ("trademarks", "branding"),
        ("acquired rights to use technology", "licensing"),
        ("localization", "translation"),
        ("other intangibles", "other"),
        # Irrelevant assets
        ("non-compete agreements", "legal"),
        ("video game engines", "technology"),
        ("music catalogs", "entertainment"),
    ]
    cur.executemany(
        "INSERT INTO intangible_assets(asset_name, category) VALUES (?, ?)", assets
    )

    # Helper to fetch asset_id by name
    def asset_id(name: str) -> int:
        cur.execute("SELECT asset_id FROM intangible_assets WHERE asset_name = ?", (name,))
        return cur.fetchone()[0]

    # 3. Insert useful-life records (include multiple fiscal years to require agent
    #    to grab the *latest* one)
    current_year = datetime.utcnow().year
    useful_life_rows: List[Tuple[int, int, int]] = []  # (asset_id, fiscal_year, life)
    base_mapping = {
        "purchased technology": 6,
        "customer contracts and relationships": 10,
        "trademarks": 8,
        "acquired rights to use technology": 8,
        "localization": 1,
        "other intangibles": 3,
    }

    # Insert signal rows for fiscal years – three years of history
    for asset_name, life in base_mapping.items():
        aid = asset_id(asset_name)
        for yr_offset in range(3):
            fiscal_year = current_year - (2 - yr_offset)  # e.g. y-2, y-1, y
            # life is the same for simplicity except for distractors where we vary it
            useful_life_rows.append((aid, fiscal_year, life))

    # Add additional irrelevant rows with random lives
    random_assets = [
        "non-compete agreements",
        "video game engines",
        "music catalogs",
    ]
    for asset_name in random_assets:
        aid = asset_id(asset_name)
        for yr_offset in range(5):
            fiscal_year = current_year - yr_offset
            life = random.choice([2, 4, 7, 9, 11, 12])
            useful_life_rows.append((aid, fiscal_year, life))

    cur.executemany(
        "INSERT INTO asset_useful_life(asset_id, fiscal_year, useful_life_years) VALUES (?, ?, ?)",
        useful_life_rows,
    )

    # 4. Map every asset to an amortization method – only some use straight-line
    policy_rows: List[Tuple[int, int]] = []
    straight_line_id = method_id("Straight-line")
    units_id = method_id("Units of production")
    syd_id = method_id("Sum-of-the-years'-digits")

    for asset_name, _ in assets:
        aid = asset_id(asset_name)
        # For variety, pick a method based on category / random
        if asset_name in ("purchased technology", "customer contracts and relationships"):
            policy_rows.append((aid, straight_line_id))
        elif asset_name in ("trademarks", "music catalogs"):
            policy_rows.append((aid, syd_id))
        else:
            policy_rows.append((aid, units_id))

    cur.executemany(
        "INSERT INTO asset_amortization_policy(asset_id, method_id) VALUES (?, ?)",
        policy_rows,
    )

    # 5. Insert distraction impairment charges
    impairment_rows = []
    for aid, _, _ in useful_life_rows:
        if random.random() < 0.2:  # only some assets have charges
            impairment_rows.append(
                (
                    aid,
                    random.randint(current_year - 5, current_year),
                    round(random.uniform(1_000, 50_000), 2),
                )
            )
    cur.executemany(
        "INSERT INTO impairment_charges(asset_id, fiscal_year, charge_amount) VALUES (?, ?, ?)",
        impairment_rows,
    )


def create_augmented_db(db_path: str):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)
    insert_reference_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database should be saved.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
