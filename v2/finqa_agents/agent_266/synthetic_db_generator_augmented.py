import argparse
import sqlite3
import random

"""
Augmented Synthetic Database Generator
--------------------------------------
This script builds a **richer / noisier** version of the original synthetic
finance database.  The goal is to keep the data necessary to answer the
question while surrounding it with additional tables and rows that are *not*
needed, thereby increasing the difficulty for an autonomous agent.

Schema Overview
===============
1. years
   - id TEXT PRIMARY KEY         e.g. '2013 ( a )'
   - canonical_year INTEGER      e.g. 2013
   - note TEXT                   arbitrary comment / noise

2. fuel_costs
   - year_id TEXT PRIMARY KEY    FK -> years(id)
   - gallons INTEGER             in millions
   - avg_price REAL              USD per gallon
   - fuel_expense INTEGER        USD millions

3. expense_category_shares
   - year_id TEXT                FK -> years(id)
   - category TEXT               e.g. 'Fuel', 'Salaries', etc.
   - pct REAL                    share of total operating expenses (%)
   PRIMARY KEY (year_id, category)

4. misc_operational_metrics  (PURE DISTRACTION)
   - metric_id INTEGER PRIMARY KEY AUTOINCREMENT
   - year_id TEXT                FK -> years(id)
   - metric_name TEXT            e.g. 'On-Time Performance'
   - metric_value REAL           arbitrary

Only the combination of rows fuel_costs(year_id = '2013 ( a )') and
expense_category_shares(year_id = '2013 ( a )', category = 'Fuel') is
required to compute the answer, yet many other rows are inserted to act as
red-herrings.
"""

################################################################################
# Helper functions to fabricate plausible-looking but irrelevant extra data    #
################################################################################

def _random_percentage(exclude: float) -> float:
    """Return a random percentage that is *not* equal to `exclude`."""
    while True:
        val = round(random.uniform(1.0, 50.0), 1)
        if abs(val - exclude) > 0.01:  # ensure it's different
            return val


def _populate_misc_metrics(cur, year_ids):
    metrics = [
        "On-Time Performance %",
        "Bag Mishandling Rate",
        "Customer Complaints",
        "Average Seat Miles (ASM)",
        "Revenue Passenger Miles (RPM)",
    ]
    for y in year_ids:
        for m in metrics:
            cur.execute(
                "INSERT INTO misc_operational_metrics (year_id, metric_name, metric_value) VALUES (?, ?, ?);",
                (y, m, round(random.uniform(1.0, 100.0), 2)),
            )

###########################################
# Main DB-building routine                #
###########################################

def build_augmented_database(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create tables
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS years (
            id TEXT PRIMARY KEY,
            canonical_year INTEGER,
            note TEXT
        );

        CREATE TABLE IF NOT EXISTS fuel_costs (
            year_id TEXT PRIMARY KEY,
            gallons INTEGER,
            avg_price REAL,
            fuel_expense INTEGER,
            FOREIGN KEY (year_id) REFERENCES years(id)
        );

        CREATE TABLE IF NOT EXISTS expense_category_shares (
            year_id TEXT,
            category TEXT,
            pct REAL,
            PRIMARY KEY (year_id, category),
            FOREIGN KEY (year_id) REFERENCES years(id)
        );

        CREATE TABLE IF NOT EXISTS misc_operational_metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id TEXT,
            metric_name TEXT,
            metric_value REAL,
            FOREIGN KEY (year_id) REFERENCES years(id)
        );
        """
    )

    ###############
    # Core years  #
    ###############
    core_rows = [
        ("2014", 2014, "post-merger first full year"),
        ("2013 ( a )", 2013, "combined stand-alone data"),
        ("2012 ( a )", 2012, "combined stand-alone data"),
    ]

    # Add several decoy / distractor years (2010, 2011, 2015)
    distractor_years = [
        ("2015", 2015, "projection"),
        ("2011", 2011, "historic"),
        ("2010", 2010, "historic"),
    ]

    cur.executemany("INSERT OR REPLACE INTO years (id, canonical_year, note) VALUES (?, ?, ?);", core_rows + distractor_years)

    ###########
    # Fuel    #
    ###########
    fuel_rows = [
        ("2014", 3644, 2.91, 10592),
        ("2013 ( a )", 3608, 3.08, 11109),
        ("2012 ( a )", 3512, 3.19, 11194),
        # distractors
        ("2015", 3680, 1.90, 6992),
        ("2011", 3400, 3.25, 11050),
        ("2010", 3300, 2.95, 9735),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO fuel_costs (year_id, gallons, avg_price, fuel_expense) VALUES (?, ?, ?, ?);",
        fuel_rows,
    )

    #############################
    # Expense category shares   #
    #############################
    # Insert the *true* share for Fuel for the core years
    core_shares = [
        ("2014", "Fuel", 33.2),
        ("2013 ( a )", "Fuel", 35.4),  # **This value is critical to get the answer**
        ("2012 ( a )", "Fuel", 35.8),
    ]

    # For every year insert a range of additional categories with random percentages
    categories = ["Salaries", "Maintenance", "Landing Fees", "Marketing", "Miscellaneous"]
    all_year_ids = [row[0] for row in core_rows + distractor_years]

    # Insert fuel first (core and also distractors BUT with random Pct to obscure)
    additional_fuel_distractors = []
    for y in ["2015", "2011", "2010"]:
        additional_fuel_distractors.append((y, "Fuel", round(random.uniform(20.0, 40.0), 1)))

    cur.executemany(
        "INSERT OR REPLACE INTO expense_category_shares (year_id, category, pct) VALUES (?, ?, ?);",
        core_shares + additional_fuel_distractors,
    )

    # Now fill random categories for all years
    for y in all_year_ids:
        used_cats = {"Fuel"}
        for cat in categories:
            pct_val = _random_percentage(exclude=35.4)  # ensure different from critical value
            cur.execute(
                "INSERT OR REPLACE INTO expense_category_shares (year_id, category, pct) VALUES (?, ?, ?);",
                (y, cat, pct_val),
            )
            used_cats.add(cat)

    ###################################
    # Miscellaneous operational metrics
    ###################################
    _populate_misc_metrics(cur, all_year_ids)

    conn.commit()
    conn.close()


###################
#  CLI Entrypoint #
###################

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to output SQLite DB"
    )
    args = parser.parse_args()

    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
