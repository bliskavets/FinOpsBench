import argparse
import os
import sqlite3
from random import randint, uniform

"""
This augmented database generator deliberately creates a *richer* schema and a lot
of additional, potentially-distracting data around the tiny nugget of
information that is actually needed to answer the question (the annual R&D
expense figures for 2015 and 2016).  
The correct data are still present, but they live behind several indirections so
that an agent will have to reason across multiple tables – ideally using the
higher-level helper tools that will be provided in *tools_augmented.py*.
"""


# -----------------------------------------------------------------------------
# Helper / seed data
# -----------------------------------------------------------------------------
YEARS_OF_INTEREST = [2014, 2015, 2016, 2017, 2018]

DEPARTMENTS = [
    (1, "Chemistry R&D"),
    (2, "Engineering R&D"),
    (3, "Process Optimisation R&D"),
]

# Exact company-wide R&D totals from the scenario text (in millions USD)
TRUE_RD_TOTALS = {
    2015: 119.0,
    2016: 78.0,
    2017: 72.0,
}

# Additional (irrelevant for the answer) financial items we will populate to
# make the DB noisy.
OTHER_FINANCIAL_ITEMS = {
    "Revenue": {
        2014: 6800,
        2015: 7020,
        2016: 6950,
        2017: 7100,
        2018: 7300,
    },
    "Net Income": {
        2014: 350,
        2015: 380,
        2016: 340,
        2017: 390,
        2018: 405,
    },
    "SG&A Expense": {
        2014: 450,
        2015: 470,
        2016: 460,
        2017: 480,
        2018: 500,
    },
}


# -----------------------------------------------------------------------------
# Database builder
# -----------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    # Wipe previous instance if present so that repeated runs are deterministic.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1) Table that simply replicates the original minimal design (for
    #    backwards compatibility – *not* used by the augmented tool-chain).
    cur.execute(
        """
        CREATE TABLE research_development_expense (
            year INTEGER PRIMARY KEY,
            amount_million REAL
        );
        """
    )

    cur.executemany(
        "INSERT INTO research_development_expense (year, amount_million) VALUES (?, ?);",
        [(y, TRUE_RD_TOTALS.get(y, uniform(60, 130))) for y in YEARS_OF_INTEREST],
    )

    # 2) Normalised schema used by the *augmented* tools.
    cur.execute(
        """
        CREATE TABLE financial_items (
            item_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE yearly_financial_data (
            data_id INTEGER PRIMARY KEY,
            item_id INTEGER REFERENCES financial_items(item_id),
            year INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            currency TEXT DEFAULT 'USD',
            UNIQUE(item_id, year)
        );
        """
    )

    # Populate financial_items.
    all_item_names = ["R&D Expense"] + list(OTHER_FINANCIAL_ITEMS.keys())
    cur.executemany(
        "INSERT INTO financial_items (name) VALUES (?);",
        [(name,) for name in all_item_names],
    )

    # Helper to map item name -> id.
    cur.execute("SELECT item_id, name FROM financial_items;")
    item_name_to_id = {name: iid for iid, name in cur.fetchall()}

    # Insert yearly data for R&D Expense (true numbers for 2015-2017 + some
    # decoy numbers for other years).
    for yr in YEARS_OF_INTEREST:
        if yr in TRUE_RD_TOTALS:
            amount = TRUE_RD_TOTALS[yr]
        else:
            # Generate a plausible random number for the decoy years.
            amount = round(uniform(60.0, 140.0), 1)
        cur.execute(
            "INSERT INTO yearly_financial_data (item_id, year, amount_million) VALUES (?, ?, ?);",
            (item_name_to_id["R&D Expense"], yr, amount),
        )

    # Insert noisy data for other financial items.
    for item_name, yearly_values in OTHER_FINANCIAL_ITEMS.items():
        for yr, amt in yearly_values.items():
            cur.execute(
                "INSERT INTO yearly_financial_data (item_id, year, amount_million) VALUES (?, ?, ?);",
                (item_name_to_id[item_name], yr, amt),
            )

    # 3) Department-level R&D split – adds one more indirection.
    cur.execute(
        """
        CREATE TABLE rd_departments (
            dept_id INTEGER PRIMARY KEY,
            dept_name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE rd_department_expense (
            dept_id INTEGER REFERENCES rd_departments(dept_id),
            year INTEGER NOT NULL,
            amount_million REAL NOT NULL,
            UNIQUE(dept_id, year)
        );
        """
    )

    # Populate departments
    cur.executemany("INSERT INTO rd_departments (dept_id, dept_name) VALUES (?, ?);", DEPARTMENTS)

    # Helper: generate a random partition of an amount into n positive parts.
    def random_partition(total: float, n: int):
        cuts = sorted([uniform(0, total) for _ in range(n - 1)])
        parts = [cuts[0]] + [cuts[i] - cuts[i - 1] for i in range(1, n - 1)] + [total - cuts[-1]]
        return [round(p, 2) for p in parts]

    for yr in YEARS_OF_INTEREST:
        total = TRUE_RD_TOTALS.get(yr)
        if total is None:
            total = round(uniform(60.0, 140.0), 1)
        parts = random_partition(total, len(DEPARTMENTS))
        for (dept_id, _), part_amt in zip(DEPARTMENTS, parts):
            cur.execute(
                "INSERT INTO rd_department_expense (dept_id, year, amount_million) VALUES (?, ?, ?);",
                (dept_id, yr, part_amt),
            )

    # 4) Exchange rates table (completely irrelevant for the current task but
    #    useful noise for more advanced tasks where currency conversion might
    #    come into play).
    cur.execute(
        """
        CREATE TABLE exchange_rates (
            date TEXT,
            from_currency TEXT,
            to_currency TEXT,
            rate REAL,
            PRIMARY KEY(date, from_currency, to_currency)
        );
        """
    )

    # Insert a handful of arbitrary exchange rates.
    sample_rates = [
        ("2015-12-31", "EUR", "USD", 1.09),
        ("2016-12-31", "EUR", "USD", 1.05),
        ("2017-12-31", "EUR", "USD", 1.18),
    ]
    cur.executemany("INSERT INTO exchange_rates VALUES (?, ?, ?, ?);", sample_rates)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance database for tool-driven QA tasks."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
