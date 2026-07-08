import argparse
import os
import random
import sqlite3

"""
This *augmented* database generator builds on the minimal database that was
sufficient to answer the question.  We add additional tables, entities and
rows that are not required to obtain the answer in order to increase task
complexity and the probability that an agent explores irrelevant paths.

Schema (SQLite)
----------------
companies(
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL
)

investment_types(
    id INTEGER PRIMARY KEY,
    type_name TEXT UNIQUE NOT NULL
)

investments(
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL,
    type_id INTEGER NOT NULL,
    year INTEGER NOT NULL,
    amount_million REAL NOT NULL,
    FOREIGN KEY(company_id) REFERENCES companies(id),
    FOREIGN KEY(type_id)   REFERENCES investment_types(id)
)

Extra noise: a couple more companies, multiple investment types, and several
rows of data that do *not* contribute to the final answer.
"""

COMPANIES = [
    "ETBH",          # the company that appears in the scenario
    "OtherBank",
    "FooFinancial"
]

INVESTMENT_TYPES = [
    "FHLB stock",    # the relevant one
    "Common stock",
    "Municipal bonds",
    "Corporate bonds"
]

def create_schema(cur):
    cur.executescript(
        """
        CREATE TABLE companies(
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE investment_types(
            id INTEGER PRIMARY KEY,
            type_name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE investments(
            id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            type_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id),
            FOREIGN KEY(type_id)   REFERENCES investment_types(id)
        );
        """
    )


def populate_reference_data(cur):
    # insert companies
    cur.executemany("INSERT INTO companies(name) VALUES (?);", [(c,) for c in COMPANIES])

    # insert types
    cur.executemany("INSERT INTO investment_types(type_name) VALUES (?);", [(t,) for t in INVESTMENT_TYPES])


def get_id(cur, table, column, value):
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unable to find id for {value} in {table}.{column}")
    return row[0]


def populate_investments(cur):
    random.seed(42)  # deterministic noise data
    # Convenience: cache ids
    company_ids = {name: get_id(cur, "companies", "name", name) for name in COMPANIES}
    type_ids = {t: get_id(cur, "investment_types", "type_name", t) for t in INVESTMENT_TYPES}

    # --------------- Relevant rows ----------------
    relevant_rows = [
        (company_ids["ETBH"], type_ids["FHLB stock"], 2012, 67.4),
        (company_ids["ETBH"], type_ids["FHLB stock"], 2013, 61.4),
    ]

    # --------------- Irrelevant noise -------------
    noise_rows = []
    years = [2011, 2012, 2013, 2014]
    for comp in COMPANIES:
        for inv_type in INVESTMENT_TYPES:
            for yr in years:
                # Skip the two already inserted relevant rows to avoid duplicates
                if comp == "ETBH" and inv_type == "FHLB stock" and yr in (2012, 2013):
                    continue
                amt = round(random.uniform(10, 200), 2)
                noise_rows.append((company_ids[comp], type_ids[inv_type], yr, amt))

    rows_to_insert = relevant_rows + noise_rows
    cur.executemany(
        "INSERT INTO investments(company_id, type_id, year, amount_million) VALUES(?, ?, ?, ?);",
        rows_to_insert,
    )


def create_db(db_path: str):
    # remove if exists to allow regeneration
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # build schema & populate
    create_schema(cur)
    populate_reference_data(cur)
    populate_investments(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument("--output", default="synthetic_finance.db", help="where to write sqlite db file")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()