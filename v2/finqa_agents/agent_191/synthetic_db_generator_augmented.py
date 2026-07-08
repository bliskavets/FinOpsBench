import argparse
import os
import sqlite3
from random import uniform, randint, seed


def generate_augmented_db(db_path: str):
    """Create a more complex SQLite database modelling several companies and
    multiple financial-ratio families.  The schema is intentionally split
    into several tables (a small star-schema) to increase the number of hops
    an agent has to perform in order to locate the desired information.
    """
    # Ensure deterministic pseudo-random numbers for the filler rows so that
    # regeneration is reproducible.
    seed(42)

    # Remove any pre-existing database
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        /* Dimension table: list of companies */
        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL UNIQUE
        );

        /* Dimension table: list of ratio definitions */
        CREATE TABLE ratio_definitions (
            ratio_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            ratio_name   TEXT NOT NULL UNIQUE,
            description  TEXT
        );

        /* Fact table: actual ratio values per company & year */
        CREATE TABLE ratio_values (
            ratio_id     INTEGER NOT NULL,
            company_id   INTEGER NOT NULL,
            year         INTEGER NOT NULL,
            ratio_value  REAL    NOT NULL,
            PRIMARY KEY (ratio_id, company_id, year),
            FOREIGN KEY (ratio_id)  REFERENCES ratio_definitions (ratio_id),
            FOREIGN KEY (company_id) REFERENCES companies (company_id)
        );

        /* Totally unrelated table meant to act as noise */
        CREATE TABLE macro_economic_scenarios (
            scenario_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            year         INTEGER NOT NULL,
            gdp_growth   REAL,
            inflation    REAL
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate dimension tables
    # ------------------------------------------------------------------
    companies = [
        ("Entergy",),
        ("Duke Energy",),
        ("NextEra Energy",),
    ]
    cur.executemany("INSERT INTO companies (name) VALUES (?);", companies)

    ratios = [
        ("debt_to_capital", "Total debt divided by total capital"),
        ("debt_to_capital_excl_secur", "Debt to capital excluding securitisation bonds"),
        ("net_debt_to_net_cap", "Net debt to net capital excluding securitisation bonds"),
        ("current_ratio", "Current assets divided by current liabilities"),
    ]
    cur.executemany(
        "INSERT INTO ratio_definitions (ratio_name, description) VALUES (?, ?);",
        ratios,
    )

    # Helper dictionaries: map names to IDs for easier insertion
    cur.execute("SELECT company_id, name FROM companies;")
    company_id_map = {name: cid for cid, name in cur.fetchall()}

    cur.execute("SELECT ratio_id, ratio_name FROM ratio_definitions;")
    ratio_id_map = {name: rid for rid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert the KEY data required to answer the task.
    # We keep exact values as given in the scenario (57.9 & 58.7) so that
    # later tools can fetch them and compute 1.38%.
    # ------------------------------------------------------------------
    key_rows = [
        (
            ratio_id_map["debt_to_capital"],
            company_id_map["Entergy"],
            2013,
            57.9,
        ),
        (
            ratio_id_map["debt_to_capital"],
            company_id_map["Entergy"],
            2012,
            58.7,
        ),
    ]
    cur.executemany(
        "INSERT INTO ratio_values (ratio_id, company_id, year, ratio_value) VALUES (?, ?, ?, ?);",
        key_rows,
    )

    # ------------------------------------------------------------------
    # Insert a variety of *distractor* rows for other companies, ratios & years
    # to make the environment noisier.
    # ------------------------------------------------------------------
    distractor_rows = []
    years = [2010, 2011, 2012, 2013, 2014]
    for comp in company_id_map.values():
        for ratio in ratio_id_map.values():
            for yr in years:
                # Skip the two key rows we have already inserted
                if (
                    comp == company_id_map["Entergy"]
                    and ratio == ratio_id_map["debt_to_capital"]
                    and yr in (2012, 2013)
                ):
                    continue

                # Random float between 20 and 100 (not too realistic, but fine)
                val = round(uniform(20.0, 100.0), 2)
                distractor_rows.append((ratio, comp, yr, val))

    cur.executemany(
        "INSERT INTO ratio_values (ratio_id, company_id, year, ratio_value) VALUES (?, ?, ?, ?);",
        distractor_rows,
    )

    # ------------------------------------------------------------------
    # Populate the macro_economic_scenarios table to add more noise.
    # ------------------------------------------------------------------
    macro_rows = [
        (yr, round(uniform(-2.0, 5.0), 2), round(uniform(0.5, 4.0), 2)) for yr in range(2010, 2016)
    ]
    cur.executemany(
        "INSERT INTO macro_economic_scenarios (year, gdp_growth, inflation) VALUES (?, ?, ?);",
        macro_rows,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite file will be stored.",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)
