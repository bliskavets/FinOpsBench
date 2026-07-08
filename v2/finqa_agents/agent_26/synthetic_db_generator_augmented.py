import argparse
import sqlite3
import random
from pathlib import Path

"""
This generator creates a *richer* SQLite database than the minimal one built
in the first phase.  We explicitly separate the data into multiple tables and
add a lot of noise (extra years, countries & asset-types) so that an agent must
follow a longer reasoning path to obtain the required figures.

Schema
------
1. countries(id INTEGER PK, name TEXT UNIQUE, region TEXT)
2. years(id INTEGER PK, year INTEGER UNIQUE)
3. asset_types(id INTEGER PK, code TEXT UNIQUE, description TEXT)
4. assets(
       country_id  INTEGER FK -> countries.id,
       year_id     INTEGER FK -> years.id,
       asset_type  INTEGER FK -> asset_types.id,
       amount_bil  REAL,                  -- billions of USD
       PRIMARY KEY (country_id, year_id, asset_type)
   )

Only rows with asset_type == "conduit_assets" are relevant to the final
question, yet we generate plenty of extra rows to mislead the agent.
"""

# ---------------------- canonical conduit data (needed for the answer) ---------
COUNTRY_AMOUNTS_2008 = {
    "united states": 11.09,
    "australia": 4.30,
    "great britain": 1.97,
    "spain": 1.71,
    "italy": 1.66,
    "portugal": 0.62,
    "germany": 0.57,
    "netherlands": 0.40,
    "belgium": 0.29,
    "greece": 0.27,
    "other": 1.01,
}
COUNTRY_AMOUNTS_2007 = {
    "united states": 12.14,
    "australia": 6.10,
    "great britain": 2.93,
    "spain": 1.90,
    "italy": 1.86,
    "portugal": 0.70,
    "germany": 0.70,
    "netherlands": 0.55,
    "belgium": 0.31,
    "greece": 0.31,
    "other": 1.26,
}

# Extra noise countries & regions ------------------------------------------------
NOISE_COUNTRIES = {
    "canada": "north america",
    "france": "europe",
    "mexico": "north america",
    "japan": "asia",
    "china": "asia",
}

# All regions we will use --------------------------------------------------------
REGION_MAPPING = {
    "united states": "north america",
    "australia": "oceania",
    "great britain": "europe",
    "spain": "europe",
    "italy": "europe",
    "portugal": "europe",
    "germany": "europe",
    "netherlands": "europe",
    "belgium": "europe",
    "greece": "europe",
    "other": "mixed",
    **NOISE_COUNTRIES,
}

# Extra years to mislead ---------------------------------------------------------
EXTRA_YEARS = [2006, 2009, 2010]

# Asset types --------------------------------------------------------------------
ASSET_TYPES = {
    "conduit_assets": "Total assets held in conduits (billions USD)",
    "mortgage_loans": "Residential mortgage loan positions",
    "auto_loans": "Auto loan portfolios",
    "credit_card": "Credit-card receivables",
    "student_loans": "Student loan pools",
}

# ------------------------------ helpers ----------------------------------------

def create_tables(cur):
    cur.executescript(
        """
        DROP TABLE IF EXISTS assets;
        DROP TABLE IF EXISTS countries;
        DROP TABLE IF EXISTS years;
        DROP TABLE IF EXISTS asset_types;

        CREATE TABLE countries(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            region TEXT
        );

        CREATE TABLE years(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE asset_types(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            description TEXT
        );

        CREATE TABLE assets(
            country_id INTEGER,
            year_id INTEGER,
            asset_type INTEGER,
            amount_bil REAL,
            PRIMARY KEY (country_id, year_id, asset_type),
            FOREIGN KEY (country_id) REFERENCES countries(id),
            FOREIGN KEY (year_id) REFERENCES years(id),
            FOREIGN KEY (asset_type) REFERENCES asset_types(id)
        );
        """
    )


def populate_reference_tables(cur):
    # Countries
    all_countries = list(REGION_MAPPING.keys())
    cur.executemany(
        "INSERT INTO countries(name, region) VALUES (?, ?);",
        [(c, REGION_MAPPING[c]) for c in all_countries],
    )

    # Years (2006-2010) *plus* vital 2007 & 2008
    years = sorted({2007, 2008, *EXTRA_YEARS})
    cur.executemany("INSERT INTO years(year) VALUES (?);", [(y,) for y in years])

    # Asset types
    cur.executemany(
        "INSERT INTO asset_types(code, description) VALUES (?, ?);",
        list(ASSET_TYPES.items()),
    )


def _id_lookup(cur, table: str, key_col: str, value):
    return cur.execute(f"SELECT id FROM {table} WHERE {key_col} = ?", (value,)).fetchone()[0]


def populate_assets_table(cur):
    # Convenience maps
    country_id = lambda c: _id_lookup(cur, "countries", "name", c)
    year_id = lambda y: _id_lookup(cur, "years", "year", y)
    asset_id = lambda a: _id_lookup(cur, "asset_types", "code", a)

    # 2007 & 2008 accurate conduit figures ------------------------------------
    for year, dataset in [(2007, COUNTRY_AMOUNTS_2007), (2008, COUNTRY_AMOUNTS_2008)]:
        for country, amt in dataset.items():
            cur.execute(
                """
                INSERT INTO assets(country_id, year_id, asset_type, amount_bil)
                VALUES (?,?,?,?);
                """,
                (
                    country_id(country),
                    year_id(year),
                    asset_id("conduit_assets"),
                    amt,
                ),
            )

    # Noise data for other years & asset types --------------------------------
    random.seed(42)
    all_countries = list(REGION_MAPPING.keys())
    for year in EXTRA_YEARS + [2007, 2008]:
        for country in all_countries:
            for asset_code in ASSET_TYPES:
                if asset_code == "conduit_assets" and year in (2007, 2008):
                    # already inserted accurate data above; skip
                    continue
                # fabricate random noise 0-15 billions
                amount = round(random.uniform(0, 15), 2)
                cur.execute(
                    "INSERT OR IGNORE INTO assets(country_id, year_id, asset_type, amount_bil) VALUES (?,?,?,?);",
                    (
                        country_id(country),
                        year_id(year),
                        asset_id(asset_code),
                        amount,
                    ),
                )


def create_augmented_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    create_tables(cur)
    populate_reference_tables(cur)
    populate_assets_table(cur)

    conn.commit()
    conn.close()


# ------------------------------ entry-point ------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for conduit-assets question")
    parser.add_argument("--output", default=str(Path(__file__).parent / "synthetic_finance.db"))
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented DB created at {args.output}")


if __name__ == "__main__":
    main()