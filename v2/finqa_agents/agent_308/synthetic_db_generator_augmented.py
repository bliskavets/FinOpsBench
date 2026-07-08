import argparse
import os
import sqlite3
import random

"""
Synthetic Database Generator – Augmented Version
------------------------------------------------
This script builds a *richer* sqlite database that keeps the key facts
necessary to answer the question but hides them behind a more layered
schema and plenty of distracting data.

Schema
======
1. fiscal_years
   - year INTEGER PRIMARY KEY

2. expense_categories
   - id   INTEGER PRIMARY KEY AUTOINCREMENT
   - name TEXT UNIQUE                     -- e.g. "amortization", "interest expense"

3. expenses  (one per year & category)
   - id            INTEGER PRIMARY KEY AUTOINCREMENT
   - year          INTEGER              -- FK → fiscal_years(year)
   - category_id   INTEGER              -- FK → expense_categories(id)
   - total_amount_million REAL          -- stored as *positive* numbers

4. components  (reference table of possible breakdown drivers)
   - id   INTEGER PRIMARY KEY AUTOINCREMENT
   - name TEXT UNIQUE                  -- e.g. "term c-2 loan facility conversion"

5. expense_breakdown  (link table mapping an expense to 0-N components)
   - id           INTEGER PRIMARY KEY AUTOINCREMENT
   - expense_id   INTEGER              -- FK → expenses(id)
   - component_id INTEGER              -- FK → components(id)
   - amount_million REAL               -- positive value

The information flow that yields the answer is now:
  fiscal_years → expenses (filter on category “amortization” & year 2013)
               → expense_breakdown (join) → components (filter keyword "term c-2")

Noise
-----
To mislead overly greedy agents, for *each* table we also insert a fair amount
of unrelated rows: extra fiscal years, extra categories, expense rows for
those categories, and component mappings that have nothing to do with the
question.  Only one specific combination of rows leads to the numbers 5.0 and
1.0 required for the 20 % answer.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"


def build_db(db_path: str):
    # Ensure idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    con = sqlite3.connect(db_path)
    cur = con.cursor()

    # ------------------------------------------------------------------
    #  Create schema
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE fiscal_years (
            year INTEGER PRIMARY KEY
        );

        CREATE TABLE expense_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        );

        CREATE TABLE expenses (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            year          INTEGER,
            category_id   INTEGER,
            total_amount_million REAL,
            FOREIGN KEY (year)        REFERENCES fiscal_years(year),
            FOREIGN KEY (category_id) REFERENCES expense_categories(id)
        );

        CREATE TABLE components (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE
        );

        CREATE TABLE expense_breakdown (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_id   INTEGER,
            component_id INTEGER,
            amount_million REAL,
            FOREIGN KEY (expense_id)   REFERENCES expenses(id),
            FOREIGN KEY (component_id) REFERENCES components(id)
        );
        """
    )

    # ------------------------------------------------------------------
    #  Populate reference tables (years, categories, components)
    # ------------------------------------------------------------------
    years = [2010, 2011, 2012, 2013, 2014, 2015]
    cur.executemany("INSERT INTO fiscal_years(year) VALUES (?)", [(y,) for y in years])

    categories = [
        "amortization",
        "depreciation",
        "interest expense",
        "research & development",
    ]
    cur.executemany("INSERT INTO expense_categories(name) VALUES (?)", [(c,) for c in categories])

    # Fetch category ids for convenience
    cur.execute("SELECT id, name FROM expense_categories")
    cat_id_map = {name: cid for cid, name in cur.fetchall()}

    # Components (some needed, some noise)
    component_names = [
        "term c-2 loan facility conversion",          # <—— relevant
        "6.625% notes redemption",                    # <—— relevant
        "bond issuance costs",
        "equipment lease termination",
        "software impairment",
        "goodwill write-down",
        "licence renewal fees",
    ]
    cur.executemany("INSERT INTO components(name) VALUES (?)", [(n,) for n in component_names])

    # Map name→id for later use
    cur.execute("SELECT id, name FROM components")
    comp_id_map = {name: cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    #  Insert EXPENSE rows – one per (year, category)
    # ------------------------------------------------------------------
    expense_rows = []
    rng = random.Random(42)

    for y in years:
        for cat in categories:
            # For amortization 2013 we use the *true* value 5.0; others we
            # synthesise (1-20)
            if cat == "amortization" and y == 2013:
                total = 5.0
            else:
                total = round(rng.uniform(1.0, 20.0), 1)
            expense_rows.append((y, cat_id_map[cat], total))

    cur.executemany(
        "INSERT INTO expenses(year, category_id, total_amount_million) VALUES (?,?,?)",
        expense_rows,
    )

    # Map (year, category) to expense_id
    cur.execute("SELECT id, year, category_id FROM expenses")
    exp_idx = {}
    for eid, yr, cid in cur.fetchall():
        exp_idx[(yr, cid)] = eid

    # ------------------------------------------------------------------
    #  Insert BREAKDOWN rows
    # ------------------------------------------------------------------
    breakdown_rows = []

    # Actual breakdown for *amortization 2013*
    exp_id = exp_idx[(2013, cat_id_map["amortization"])]
    breakdown_rows.extend([
        (exp_id, comp_id_map["6.625% notes redemption"], 4.0),
        (exp_id, comp_id_map["term c-2 loan facility conversion"], 1.0),
    ])

    # Noise breakdowns – random allocations that add up to the synthetic totals
    for (yr, cid), eid in exp_idx.items():
        # Skip the one real case we already handled
        if yr == 2013 and cid == cat_id_map["amortization"]:
            continue

        total = cur.execute(
            "SELECT total_amount_million FROM expenses WHERE id = ?", (eid,)
        ).fetchone()[0]

        # Split total into 2-4 random component slices
        remaining = total
        slices = rng.randint(2, 4)
        for i in range(slices - 1):
            amt = round(rng.uniform(0.1, remaining - 0.1 * (slices - i)), 1)
            remaining = round(remaining - amt, 1)
            comp_id = rng.choice(list(comp_id_map.values()))
            breakdown_rows.append((eid, comp_id, amt))
        # last slice
        breakdown_rows.append((eid, rng.choice(list(comp_id_map.values())), remaining))

    cur.executemany(
        "INSERT INTO expense_breakdown(expense_id, component_id, amount_million) VALUES (?,?,?)",
        breakdown_rows,
    )

    con.commit()
    con.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=DB_DEFAULT_PATH,
                        help="Path where the sqlite database will be written")
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
