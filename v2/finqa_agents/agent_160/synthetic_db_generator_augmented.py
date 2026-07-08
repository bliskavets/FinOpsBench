import argparse
import random
import sqlite3
from pathlib import Path

"""
Augmented Synthetic Database Generator for the Entergy New Orleans scenario.

Compared with the minimal database, this version adds several tables and many
rows that are NOT necessary for answering the target question.  The goal is to
introduce plausible but irrelevant data so that tool-using agents must follow a
multi-hop path and avoid distractions.

Schema overview
---------------
1. years(year INTEGER PRIMARY KEY)
   – Helper / dimension table.

2. net_revenue_yearly(year INTEGER PRIMARY KEY, amount REAL NOT NULL)
   – Same as in the basic DB, but we also populate extra years to mislead.

3. revenue_sources(id INTEGER PRIMARY KEY AUTOINCREMENT,
                   year INTEGER NOT NULL, source TEXT NOT NULL,
                   amount REAL NOT NULL,
                   FOREIGN KEY(year) REFERENCES years(year))
   – Break-down of revenue by source (unnecessary for the final answer).

4. variance_components(id INTEGER PRIMARY KEY AUTOINCREMENT,
                       name TEXT NOT NULL UNIQUE,
                       category TEXT DEFAULT 'revenue')
   – Master list of variance component names.

5. variance_amounts(id INTEGER PRIMARY KEY AUTOINCREMENT,
                    component_id INTEGER NOT NULL,
                    period_start_year INTEGER NOT NULL,
                    period_end_year INTEGER NOT NULL,
                    amount REAL NOT NULL,
                    FOREIGN KEY(component_id) REFERENCES variance_components(id))
   – Stores the variance amounts between two years (e.g., 2006-2007).

6. departments(dept_id INTEGER PRIMARY KEY AUTOINCREMENT,
               dept_name TEXT NOT NULL)
   – Irrelevant distracting table.

7. department_expenses(id INTEGER PRIMARY KEY AUTOINCREMENT,
                       dept_id INTEGER,
                       year INTEGER,
                       expense REAL,
                       FOREIGN KEY(dept_id) REFERENCES departments(dept_id))
   – More distraction.

The *actual* computation required to answer the question can still be achieved
via these tables, but now an agent will have to:
   • query net_revenue_yearly to obtain 2006 & 2007 totals, AND
   • find the id for the "fuel recovery" component in variance_components, THEN
   • look up its amount for the 2006-2007 period in variance_amounts.

Everything else is noise meant to increase task complexity.
"""

def build_database(db_path: Path):
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Safety: drop any existing objects so we can regenerate easily.
    cur.executescript(
        """
        DROP TABLE IF EXISTS department_expenses;
        DROP TABLE IF EXISTS departments;
        DROP TABLE IF EXISTS variance_amounts;
        DROP TABLE IF EXISTS variance_components;
        DROP TABLE IF EXISTS revenue_sources;
        DROP TABLE IF EXISTS net_revenue_yearly;
        DROP TABLE IF EXISTS years;
        """
    )

    # Create the schema
    cur.executescript(
        """
        CREATE TABLE years (
            year INTEGER PRIMARY KEY
        );

        CREATE TABLE net_revenue_yearly (
            year INTEGER PRIMARY KEY,
            amount REAL NOT NULL,
            FOREIGN KEY(year) REFERENCES years(year)
        );

        CREATE TABLE revenue_sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            source TEXT NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(year) REFERENCES years(year)
        );

        CREATE TABLE variance_components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category TEXT DEFAULT 'revenue'
        );

        CREATE TABLE variance_amounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            component_id INTEGER NOT NULL,
            period_start_year INTEGER NOT NULL,
            period_end_year INTEGER NOT NULL,
            amount REAL NOT NULL,
            FOREIGN KEY(component_id) REFERENCES variance_components(id)
        );

        CREATE TABLE departments (
            dept_id INTEGER PRIMARY KEY AUTOINCREMENT,
            dept_name TEXT NOT NULL
        );

        CREATE TABLE department_expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dept_id INTEGER,
            year INTEGER,
            expense REAL,
            FOREIGN KEY(dept_id) REFERENCES departments(dept_id)
        );
        """
    )

    # Insert year dimension rows (2005-2010 to add irrelevant data)
    years = [(y,) for y in range(2005, 2011)]
    cur.executemany("INSERT INTO years(year) VALUES (?);", years)

    # Net revenue totals (amounts in millions of dollars – only 2006 & 2007 are critical)
    net_revenue_rows = [
        (2005, 210.0),   # noise
        (2006, 192.2),   # critical
        (2007, 231.0),   # critical
        (2008, 250.5),   # noise
        (2009, 247.3),   # noise
        (2010, 260.9),   # noise
    ]
    cur.executemany(
        "INSERT INTO net_revenue_yearly(year, amount) VALUES (?, ?);",
        net_revenue_rows,
    )

    # Populate revenue_sources with arbitrary breakdown numbers (just distractions)
    random.seed(42)
    sources = ["residential", "commercial", "industrial", "wholesale", "other"]
    for year, total in net_revenue_rows:
        # Generate 5 random fractions that sum to roughly the total
        remaining = total
        for i, src in enumerate(sources):
            if i == len(sources) - 1:
                amount = remaining
            else:
                amount = round(random.uniform(0.1, 0.3) * total, 1)
                remaining -= amount
            cur.execute(
                "INSERT INTO revenue_sources(year, source, amount) VALUES (?, ?, ?);",
                (year, src, amount),
            )

    # Insert variance components master rows (include distractors as well)
    components = [
        "fuel recovery",
        "volume/weather",
        "rider revenue",
        "net wholesale revenue",
        "other",
        "marketing initiatives",
        "regulatory adjustments",
    ]
    for name in components:
        cur.execute("INSERT INTO variance_components(name) VALUES (?);", (name,))

    # Helper: map component name -> id
    cur.execute("SELECT id, name FROM variance_components;")
    comp_id_map = {name: cid for cid, name in cur.fetchall()}

    # Insert variance amounts for the 2006-2007 bridge (critical + distractors)
    variance_rows = [
        (comp_id_map["fuel recovery"], 2006, 2007, 42.6),       # critical
        (comp_id_map["volume/weather"], 2006, 2007, 25.6),      # noise
        (comp_id_map["rider revenue"], 2006, 2007, 8.5),        # noise
        (comp_id_map["net wholesale revenue"], 2006, 2007, -41.2), # noise
        (comp_id_map["other"], 2006, 2007, 3.3),                # noise
        # Add irrelevant variance rows for other year pairs
        (comp_id_map["fuel recovery"], 2007, 2008, 10.2),
        (comp_id_map["marketing initiatives"], 2008, 2009, 5.7),
    ]
    cur.executemany(
        """
        INSERT INTO variance_amounts(component_id, period_start_year, period_end_year, amount)
        VALUES (?, ?, ?, ?);
        """,
        variance_rows,
    )

    # Insert departments and random expenses (pure distraction)
    depts = ["generation", "transmission", "distribution", "admin", "compliance"]
    for d in depts:
        cur.execute("INSERT INTO departments(dept_name) VALUES (?);", (d,))
    cur.execute("SELECT dept_id FROM departments;")
    dept_ids = [row[0] for row in cur.fetchall()]
    for year in range(2005, 2011):
        for dept_id in dept_ids:
            expense = round(random.uniform(5, 30), 2)
            cur.execute(
                "INSERT INTO department_expenses(dept_id, year, expense) VALUES (?, ?, ?);",
                (dept_id, year, expense),
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created")
    args = parser.parse_args()

    build_database(Path(args.output))


if __name__ == "__main__":
    main()
