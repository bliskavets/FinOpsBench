import argparse
import sqlite3
from typing import List, Tuple

"""
This augmented synthetic DB generator builds on top of the minimal version.  
We purposefully split the information across multiple tables and add many
irrelevant rows / noise to make the reasoning path longer for the agent.

Tables created
--------------
1. expense_details
    Columns: id (PK), year, category, amount_millions
    Holds the dollar amount (in millions) for each operating-expense category
    (Fuel, Labor, Maintenance, Other, etc.).  Only the *Fuel* row is strictly
    required to answer our target question, but other categories are inserted
    to increase complexity.

2. expense_percentages
    Columns: id (PK), year, category, percent_total
    Holds what percentage of total operating expenses each category represents.
    Again, only the *Fuel* row is necessary for 2018, but full breakdowns are
    provided for verisimilitude.

3. fuel_consumption
    Extra noise table that is **not** necessary for answering the question but
    mimics the original data (gallons & price per gallon). This is here to lure
    an agent into potentially unnecessary tool calls / reasoning branches.

The correct answer (total operating expenses 2018) is still derivable through:
    total_op_expenses = fuel_amount_millions / (fuel_percent / 100)
where both operands now live in *different* tables.
"""

DB_SCHEMA = """
CREATE TABLE IF NOT EXISTS expense_details (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    category TEXT NOT NULL,
    amount_millions REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS expense_percentages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    category TEXT NOT NULL,
    percent_total REAL NOT NULL   -- stored as percentage, e.g. 23.6 for 23.6%
);

-- A pure distraction table mirroring the wording in the scenario
CREATE TABLE IF NOT EXISTS fuel_consumption (
    year INTEGER PRIMARY KEY,
    gallons INTEGER,
    avg_price_per_gallon REAL
);
"""


# -----------------------------
# Data preparation helpers
# -----------------------------

def build_expense_rows(year: int,
                       total_op_expenses: float,
                       breakdown: List[Tuple[str, float]]) -> Tuple[List[Tuple[int, str, float]],
                                                                    List[Tuple[int, str, float]]]:
    """Return rows for expense_details and expense_percentages for a given year.

    breakdown: list of (category, percent_total) where percent_total sums to 100.
    """
    detail_rows = []
    percent_rows = []
    for category, pct in breakdown:
        amount = round(total_op_expenses * (pct / 100.0), 2)  # round to 0.01 mio
        detail_rows.append((year, category, amount))
        percent_rows.append((year, category, pct))
    return detail_rows, percent_rows


# -----------------------------
# Static dataset used in the DB
# -----------------------------

years_core = {
    2018: {
        "fuel_amount": 9896,
        "fuel_percent": 23.6,
    },
    2017: {
        "fuel_amount": 7510,
        "fuel_percent": 19.6,
    },
    2016: {
        "fuel_amount": 6180,
        "fuel_percent": 17.6,
    },
}

# Compute total operating expenses from the relationship fuel = pct * total
for y, vals in years_core.items():
    vals["total_op"] = round(vals["fuel_amount"] / (vals["fuel_percent"] / 100.0), 2)

# Define full category breakdowns per year (percentages MUST sum to 100)
category_breakdowns = {
    2018: [
        ("Fuel", 23.6),
        ("Labor", 27.0),
        ("Maintenance", 14.5),
        ("Airport & Navigation", 6.0),
        ("Aircraft Leasing", 4.0),
        ("Selling, General & Admin", 9.0),
        ("Other", 15.9),
    ],
    2017: [
        ("Fuel", 19.6),
        ("Labor", 29.2),
        ("Maintenance", 15.1),
        ("Airport & Navigation", 6.2),
        ("Aircraft Leasing", 4.3),
        ("Selling, General & Admin", 9.8),
        ("Other", 16.0),
    ],
    2016: [
        ("Fuel", 17.6),
        ("Labor", 30.1),
        ("Maintenance", 15.7),
        ("Airport & Navigation", 6.4),
        ("Aircraft Leasing", 4.6),
        ("Selling, General & Admin", 10.1),
        ("Other", 15.5),
    ],
}

# Additional noise years with random-ish data unrelated to the question
extra_years = {
    2015: {
        "fuel_amount": 7900,
        "fuel_percent": 21.1,
        "gallons": 4600,
        "avg_price": 1.72,
    },
    2014: {
        "fuel_amount": 11200,
        "fuel_percent": 30.0,
        "gallons": 4900,
        "avg_price": 2.29,
    },
}

# -----------------------------
# DB generation routine
# -----------------------------

def generate_db(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create tables
    cur.executescript(DB_SCHEMA)
    conn.commit()

    # Purge existing data (if any)
    cur.execute("DELETE FROM expense_details;")
    cur.execute("DELETE FROM expense_percentages;")
    cur.execute("DELETE FROM fuel_consumption;")
    conn.commit()

    # Insert core years data
    for year, core_vals in years_core.items():
        total_op = core_vals["total_op"]
        breakdown = category_breakdowns[year]
        detail_rows, percent_rows = build_expense_rows(year, total_op, breakdown)

        cur.executemany(
            "INSERT INTO expense_details (year, category, amount_millions) VALUES (?, ?, ?);",
            detail_rows,
        )
        cur.executemany(
            "INSERT INTO expense_percentages (year, category, percent_total) VALUES (?, ?, ?);",
            percent_rows,
        )

        # Populate distraction table (fuel_consumption)
        # Use the original gallons & price values from the prompt for authenticity
        if year == 2018:
            gallons, price = 4447, 2.23
        elif year == 2017:
            gallons, price = 4352, 1.73
        elif year == 2016:
            gallons, price = 4347, 1.42
        else:
            gallons, price = None, None  # should not happen here
        cur.execute(
            "INSERT OR REPLACE INTO fuel_consumption (year, gallons, avg_price_per_gallon) VALUES (?, ?, ?);",
            (year, gallons, price),
        )

    # Insert extra/irrelevant years (noise)
    for year, vals in extra_years.items():
        fuel_amt = vals["fuel_amount"]
        fuel_pct = vals["fuel_percent"]
        total_op = round(fuel_amt / (fuel_pct / 100.0), 2)
        # Simple two-category split for noise
        breakdown = [("Fuel", fuel_pct), ("Other", 100 - fuel_pct)]
        detail_rows, percent_rows = build_expense_rows(year, total_op, breakdown)
        cur.executemany(
            "INSERT INTO expense_details (year, category, amount_millions) VALUES (?, ?, ?);",
            detail_rows,
        )
        cur.executemany(
            "INSERT INTO expense_percentages (year, category, percent_total) VALUES (?, ?, ?);",
            percent_rows,
        )
        cur.execute(
            "INSERT INTO fuel_consumption (year, gallons, avg_price_per_gallon) VALUES (?, ?, ?);",
            (year, vals["gallons"], vals["avg_price"]),
        )

    conn.commit()
    conn.close()


# -----------------------------
# CLI entry-point
# -----------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored.")
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
