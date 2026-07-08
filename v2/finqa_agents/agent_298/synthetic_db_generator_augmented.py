import argparse
import os
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* database generator builds a richer schema than the minimal
version used in the earlier step.  The goal is to introduce additional tables
and data relationships so that the environment is more challenging for an
agent to navigate, while still keeping the information required to answer the
question accessible (albeit in a less direct way).

Key design choices:
1. We decompose stock-based compensation into its individual components
   (stock options, RSUs, ESPP) and store them in `compensation_components`.
2. Income-tax information is decoupled into a separate table `tax_benefits`
   which includes *multiple* benefit types (only one of which is relevant).
3. Extra distraction tables (`departments`, `employees`, `other_expenses`)
   are included to enlarge the search space without being necessary for the
   final calculation.
4. A convenient *view* `v_stock_comp_totals` is added so that higher-level
   tools can either (a) query components and aggregate themselves *or* (b)
   directly read the pre-aggregated total.  This flexibility supports multi-
   hop reasoning paths.

The core figures for 2013–2015 match the scenario; 2012 and 2016 are added as
noise with plausibly realistic, but irrelevant, values.  Likewise, unrelated
benefit types ("healthcare", "pension") are inserted in `tax_benefits` to
serve as decoys.
"""


def build_database(db_path: str):
    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table: compensation_components
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS compensation_components (
            comp_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            component   TEXT    NOT NULL,   -- e.g., 'options', 'rsus', 'espp'
            amount      REAL    NOT NULL    -- USD millions (positive)
        );
        """
    )

    # ------------------------------------------------------------------
    # Table: tax_benefits
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_benefits (
            tax_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            year         INTEGER NOT NULL,
            benefit_type TEXT    NOT NULL,   -- e.g., 'stock_comp', 'healthcare'
            amount       REAL    NOT NULL    -- USD millions (usually negative)
        );
        """
    )

    # ------------------------------------------------------------------
    # Distraction tables (not required for the correct answer)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS departments (
            dept_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS employees (
            emp_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            dept_id    INTEGER,
            salary     REAL,
            FOREIGN KEY (dept_id) REFERENCES departments(dept_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS other_expenses (
            exp_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year       INTEGER NOT NULL,
            category   TEXT    NOT NULL,
            amount     REAL    NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate compensation_components
    # ------------------------------------------------------------------
    component_rows = [
        # year, component, amount (USD millions)
        (2012, "options", 1.7), (2012, "rsus", 7.9), (2012, "espp", 0.9),
        (2013, "options", 3.0), (2013, "rsus", 9.0), (2013, "espp", 1.0),
        (2014, "options", 2.0), (2014, "rsus", 10.0), (2014, "espp", 1.0),
        (2015, "options", 2.0), (2015, "rsus", 8.0), (2015, "espp", 1.0),
        (2016, "options", 2.4), (2016, "rsus", 8.5), (2016, "espp", 1.1),
    ]
    cur.executemany(
        """
        INSERT INTO compensation_components (year, component, amount)
        VALUES (?, ?, ?);
        """,
        component_rows,
    )

    # ------------------------------------------------------------------
    # Populate tax_benefits  (negative amounts represent benefits)
    # ------------------------------------------------------------------
    benefit_rows = [
        # year, benefit_type, amount
        (2012, "stock_comp", -4.0),
        (2013, "stock_comp", -5.0),
        (2014, "stock_comp", -5.0),
        (2015, "stock_comp", -4.0),
        (2016, "stock_comp", -4.2),
        # distracting benefit types
        (2015, "healthcare", -0.8),
        (2015, "pension", -1.2),
    ]
    cur.executemany(
        """
        INSERT INTO tax_benefits (year, benefit_type, amount)
        VALUES (?, ?, ?);
        """,
        benefit_rows,
    )

    # ------------------------------------------------------------------
    # Populate distraction tables with dummy data
    # ------------------------------------------------------------------
    departments = ["Finance", "Engineering", "HR", "Operations"]
    cur.executemany(
        "INSERT OR IGNORE INTO departments (name) VALUES (?);",
        [(d,) for d in departments],
    )

    # generate 40 dummy employees
    dept_ids = [row[0] for row in cur.execute("SELECT dept_id FROM departments").fetchall()]
    rnd = random.Random(42)
    employee_rows = [
        (f"Employee_{i:03d}", rnd.choice(dept_ids), rnd.uniform(50, 200)) for i in range(40)
    ]
    cur.executemany(
        "INSERT INTO employees (name, dept_id, salary) VALUES (?, ?, ?);",
        employee_rows,
    )

    # other_expenses – random filler
    categories = ["rent", "utilities", "marketing", "travel"]
    other_rows = [
        (year, rnd.choice(categories), rnd.uniform(0.5, 5.0))
        for year in range(2012, 2017)
        for _ in range(5)
    ]
    cur.executemany(
        "INSERT INTO other_expenses (year, category, amount) VALUES (?, ?, ?);",
        other_rows,
    )

    # ------------------------------------------------------------------
    # Convenience VIEW: v_stock_comp_totals
    # ------------------------------------------------------------------
    cur.execute("DROP VIEW IF EXISTS v_stock_comp_totals;")
    cur.execute(
        """
        CREATE VIEW v_stock_comp_totals AS
        SELECT year,
               SUM(amount) AS total_stock_compensation
        FROM   compensation_components
        GROUP  BY year;
        """
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be created",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
