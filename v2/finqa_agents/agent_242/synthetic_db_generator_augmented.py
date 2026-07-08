import argparse
import sqlite3
import random

"""
This *augmented* database generator builds on top of the minimal schema that was
sufficient to answer the question, but introduces additional tables, extra
rows, and a level of indirection (category lookup table) so that retrieving the
needed information requires more hops.

Schema overview
===============
1. fund_categories
   ----------------
   id             INTEGER  primary-key
   code           TEXT     short unique code (e.g. "BORR")
   full_name      TEXT     verbose description of the category
   classification TEXT     high-level bucket ("AFUDC", "CapitalisedExpense", …)

2. afudc_allowances
   ----------------
   id            INTEGER  primary-key
   fiscal_year   INTEGER
   category_id   INTEGER  -> fund_categories(id)
   amount        REAL     value in millions of dollars

3. departments        ( *noise table – not required for the task* )
4. random_fin_metrics ( *noise table – not required for the task* )

Only tables (1) and (2) are required to compute the desired percentage, but
(3) and (4) add complexity and potential distractors for the agent.
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Create / open database file
    # ------------------------------------------------------------------
    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    # Ensure a clean slate (idempotent generator)
    cur.executescript(
        """
        DROP TABLE IF EXISTS random_fin_metrics;
        DROP TABLE IF EXISTS departments;
        DROP TABLE IF EXISTS afudc_allowances;
        DROP TABLE IF EXISTS fund_categories;
        """
    )

    # ------------------------------------------------------------------
    # Core tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE fund_categories (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            code           TEXT UNIQUE NOT NULL,
            full_name      TEXT NOT NULL,
            classification TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE afudc_allowances (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year  INTEGER  NOT NULL,
            category_id  INTEGER  NOT NULL,
            amount       REAL     NOT NULL,
            FOREIGN KEY (category_id) REFERENCES fund_categories(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Distraction / noise tables (not useful to solve the task)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE departments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            dept_code   TEXT UNIQUE NOT NULL,
            dept_name   TEXT NOT NULL,
            headcount   INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE random_fin_metrics (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year  INTEGER NOT NULL,
            metric_name  TEXT    NOT NULL,
            value        REAL    NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate fund_categories (the indirection layer) – a mix of useful and
    # useless categories.
    # ------------------------------------------------------------------
    categories = [
        ("BORR", "Allowance for borrowed funds used during construction", "AFUDC"),
        ("OTHR", "Allowance for other funds used during construction", "AFUDC"),
        ("CAPINT", "Capitalised interest", "CapitalisedExpense"),
        ("DEFRC", "Deferred financing costs", "CapitalisedExpense"),
    ]

    cur.executemany(
        "INSERT INTO fund_categories (code, full_name, classification) VALUES (?, ?, ?);",
        categories,
    )

    # Helper: map from code to id
    cur.execute("SELECT id, code FROM fund_categories;")
    code_to_id = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate afudc_allowances – include the years that matter *plus* extra
    # years to increase noise.
    # ------------------------------------------------------------------
    def add(row_code: str, year: int, amount: float):
        cur.execute(
            "INSERT INTO afudc_allowances (fiscal_year, category_id, amount) VALUES (?, ?, ?);",
            (year, code_to_id[row_code], amount),
        )

    # True data from scenario (years 2013-2015)
    add("OTHR", 2015, 13)
    add("BORR", 2015, 8)
    add("OTHR", 2014, 9)
    add("BORR", 2014, 6)
    add("OTHR", 2013, 13)
    add("BORR", 2013, 6)

    # Additional synthetic years – plausible but irrelevant
    for yr in range(2010, 2013):
        # Make up numbers that roughly trend upwards to look realistic
        add("OTHR", yr, random.choice([7, 8, 9, 10]))
        add("BORR", yr, random.choice([4, 5, 6, 7]))

    # Populate other (distracting) categories for a wider range of years
    for yr in range(2010, 2016):
        add("CAPINT", yr, random.uniform(3, 11))
        add("DEFRC", yr, random.uniform(1, 5))

    # ------------------------------------------------------------------
    # Populate noise tables
    # ------------------------------------------------------------------
    # departments
    depts = [
        ("FIN", "Finance", 42),
        ("ENG", "Engineering", 128),
        ("HR", "Human Resources", 15),
        ("OPS", "Operations", 76),
    ]
    cur.executemany("INSERT INTO departments (dept_code, dept_name, headcount) VALUES (?, ?, ?);", depts)

    # random_fin_metrics – completely unrelated
    metrics = [
        "cash_conversion_cycle",
        "days_sales_outstanding",
        "current_ratio",
        "quick_ratio",
        "return_on_assets",
    ]
    rows = []
    for year in range(2010, 2016):
        for metric in metrics:
            rows.append((year, metric, random.uniform(0.1, 10.0)))
    cur.executemany(
        "INSERT INTO random_fin_metrics (fiscal_year, metric_name, value) VALUES (?, ?, ?);",
        rows,
    )

    # Finalise
    conn.commit()
    conn.close()

    print(f"Augmented synthetic database created at '{args.output}'.")


if __name__ == "__main__":
    main()
