import argparse
import sqlite3
from random import randint, seed

seed(42)  # deterministic filler data


def create_augmented_db(db_path: str):
    """Creates a more elaborate SQLite database that still contains the
    information required to answer the money-pool receivables question, but
    with additional tables, categories and rows that add complexity.

    Schema overview
    ---------------
    fiscal_years(id PK, year INTEGER UNIQUE)
    money_pool_categories(id PK, name TEXT UNIQUE)
    money_pool_balances(id PK,
                        fiscal_year_id INTEGER REFERENCES fiscal_years(id),
                        category_id    INTEGER REFERENCES money_pool_categories(id),
                        amount_thousands INTEGER)

    Only the rows where category = 'Receivables' are relevant for the target
    question. Extra categories and years are added as distractions.
    """

    # Core factual data (amounts are in thousands)
    receivables_amounts = {
        2013: 9223,
        2014: 2373,
        2015: 39926,
        2016: 33809,
    }

    # Additional (irrelevant) years and categories
    extra_years = [2012, 2017, 2018]
    categories = [
        "Receivables",  # relevant
        "Payables",
        "Interest Expense",
        "FX Hedging",
    ]

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop old objects if they exist so the generator is idempotent
        cur.executescript(
            """
            DROP TABLE IF EXISTS money_pool_balances;
            DROP TABLE IF EXISTS money_pool_categories;
            DROP TABLE IF EXISTS fiscal_years;
            """
        )

        # Create tables
        cur.execute(
            """
            CREATE TABLE fiscal_years (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL UNIQUE
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE money_pool_categories (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE money_pool_balances (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                fiscal_year_id  INTEGER NOT NULL,
                category_id     INTEGER NOT NULL,
                amount_thousands INTEGER NOT NULL,
                FOREIGN KEY(fiscal_year_id) REFERENCES fiscal_years(id),
                FOREIGN KEY(category_id)    REFERENCES money_pool_categories(id)
            );
            """
        )

        # Insert fiscal years (relevant + extra) and keep a lookup
        all_years = sorted(set(list(receivables_amounts.keys()) + extra_years))
        year_id_lookup = {}
        for yr in all_years:
            cur.execute("INSERT INTO fiscal_years(year) VALUES (?)", (yr,))
            year_id_lookup[yr] = cur.lastrowid

        # Insert categories and keep a lookup
        category_id_lookup = {}
        for cat in categories:
            cur.execute("INSERT INTO money_pool_categories(name) VALUES (?)", (cat,))
            category_id_lookup[cat] = cur.lastrowid

        # Insert balances for the relevant Receivables category
        receivables_cat_id = category_id_lookup["Receivables"]
        for yr, amt in receivables_amounts.items():
            cur.execute(
                """
                INSERT INTO money_pool_balances(fiscal_year_id, category_id, amount_thousands)
                VALUES (?, ?, ?)
                """,
                (year_id_lookup[yr], receivables_cat_id, amt),
            )

        # Insert random (irrelevant) data for the other categories and years
        irrelevant_cats = [c for c in categories if c != "Receivables"]
        for yr in all_years:
            for cat in irrelevant_cats:
                cur.execute(
                    "INSERT INTO money_pool_balances(fiscal_year_id, category_id, amount_thousands) VALUES (?, ?, ?)",
                    (year_id_lookup[yr], category_id_lookup[cat], randint(1000, 60000)),
                )

        conn.commit()



def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
