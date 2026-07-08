import argparse
import os
import sqlite3
from random import uniform, randint

"""
Augmented Synthetic Database Generator
--------------------------------------
Compared with the *minimal* database, the augmented version introduces:
    1. A **dimension table** for financial measures (aggregate_cost, fair_value, ...).
    2. A **dimension table** for financial products (loans held-for-sale carried at LOCOM
       plus several *distractor* products).
    3. A **fact table** that stores <product, year, measure, value> tuples.

Additional *distractor* rows (irrelevant products/years/measures) are generated to make
query planning harder for the agent.  However, the rows that are required to answer the
question (fair_value for 2009 & 2010 for the loans-held-for-sale-LOCOM product) are
inserted deterministically.

Schema
------
measure_dimension
    id          INTEGER PRIMARY KEY
    name        TEXT UNIQUE NOT NULL

product_dimension
    id          INTEGER PRIMARY KEY
    name        TEXT UNIQUE NOT NULL

product_measure_fact
    product_id  INTEGER  REFERENCES product_dimension(id)
    year        TEXT
    measure_id  INTEGER  REFERENCES measure_dimension(id)
    value       REAL
    PRIMARY KEY (product_id, year, measure_id)
"""

DB_PATH = "./financial_data_augmented.db"

# Deterministic core data needed for the correct answer
MANDATORY_MEASURES = [
    (1, "aggregate_cost"),
    (2, "fair_value"),
    (3, "level2"),
    (4, "level3"),
]

MANDATORY_PRODUCTS = [
    (1, "loans_held_for_sale_locom"),  # the ONLY product relevant to the task!
]

MANDATORY_FACT_ROWS = [
    # product_id, year, measure_id, value (in billions)
    (1, "2009", 2, 1.6),  # fair_value 2009
    (1, "2010", 2, 2.5),  # fair_value 2010
    (1, "2009", 1, 2.5),  # aggregate_cost 2009  (distractor but legit)
    (1, "2010", 1, 3.1),  # aggregate_cost 2010
    (1, "2009", 3, 0.3),
    (1, "2010", 3, 0.7),
    (1, "2009", 4, 1.3),
    (1, "2010", 4, 1.8),
]


def _create_schema(cur: sqlite3.Cursor):
    cur.execute("DROP TABLE IF EXISTS product_measure_fact;")
    cur.execute("DROP TABLE IF EXISTS measure_dimension;")
    cur.execute("DROP TABLE IF EXISTS product_dimension;")

    cur.execute(
        """
        CREATE TABLE measure_dimension (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE product_dimension (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE product_measure_fact (
            product_id INTEGER,
            year       TEXT,
            measure_id INTEGER,
            value      REAL,
            PRIMARY KEY (product_id, year, measure_id),
            FOREIGN KEY(product_id) REFERENCES product_dimension(id),
            FOREIGN KEY(measure_id) REFERENCES measure_dimension(id)
        );
        """
    )


def _insert_mandatory_data(cur: sqlite3.Cursor):
    cur.executemany("INSERT INTO measure_dimension(id, name) VALUES (?, ?);", MANDATORY_MEASURES)
    cur.executemany("INSERT INTO product_dimension(id, name) VALUES (?, ?);", MANDATORY_PRODUCTS)
    cur.executemany(
        "INSERT INTO product_measure_fact(product_id, year, measure_id, value) VALUES (?, ?, ?, ?);",
        MANDATORY_FACT_ROWS,
    )


def _insert_distractor_data(cur: sqlite3.Cursor):
    # Add a few more measures that look plausible
    extra_measures = [
        (5, "notional_value"),
        (6, "market_value"),
    ]
    cur.executemany("INSERT INTO measure_dimension(id, name) VALUES (?, ?);", extra_measures)

    # Add some additional (irrelevant) products
    extra_products = [
        (2, "mortgage_loans"),
        (3, "auto_loans"),
        (4, "credit_card_receivables"),
    ]
    cur.executemany("INSERT INTO product_dimension(id, name) VALUES (?, ?);", extra_products)

    # Randomly populate fact rows for these distractor products and years 2006-2012
    all_measure_ids = [row[0] for row in cur.execute("SELECT id FROM measure_dimension;").fetchall()]
    for product_id in [2, 3, 4]:
        for year in range(2006, 2013):
            for meas_id in all_measure_ids:
                # 50% chance to create a row
                if randint(0, 1):
                    value = round(uniform(0.1, 20.0), 2)
                    cur.execute(
                        "INSERT INTO product_measure_fact(product_id, year, measure_id, value) VALUES (?, ?, ?, ?);",
                        (product_id, str(year), meas_id, value),
                    )


def create_database(db_path: str = DB_PATH):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_mandatory_data(cur)
    _insert_distractor_data(cur)

    conn.commit()
    conn.close()


###############################################################################
# Main entry-point so that the script can be executed stand-alone
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic SQLite DB for the financial scenario.")
    parser.add_argument(
        "--output",
        type=str,
        default=DB_PATH,
        help="Target path of the SQLite DB (default: ./synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
