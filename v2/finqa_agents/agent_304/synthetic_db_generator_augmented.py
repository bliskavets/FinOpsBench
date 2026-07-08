import argparse
import os
import sqlite3
from datetime import datetime

"""
Augmented synthetic database generator for the finance scenario.
Adds noisy, distracting information and a more relational schema so that
retrieving the data needed for the final answer requires multiple hops.

Schema (overview)
-----------------
1. reports
   id INTEGER  PK
   report_date TEXT (YYYY-MM-DD)
   fiscal_year INTEGER
   description TEXT

2. cost_types
   id INTEGER  PK
   name TEXT UNIQUE            -- e.g. "unvested_stock_awards", "stock_options"

3. unrecognized_costs
   id INTEGER  PK
   report_id  INTEGER FK -> reports(id)
   cost_type_id INTEGER FK -> cost_types(id)
   amount REAL                    -- numeric value (e.g. 1.6)
   unit  TEXT                     -- "billion" | "million"
   currency TEXT                  -- always "USD" for this dataset
   notes TEXT

4. recognition_schedules
   id INTEGER  PK
   report_id INTEGER  FK -> reports(id)
   cost_type_id INTEGER FK -> cost_types(id)
   recognition_period_years REAL
   methodology TEXT

The target data that leads to the correct answer is stored in the intersecting
(row for 2009-12-31, cost_type "unvested_stock_awards").  Many other rows are
inserted to mis-lead a naïve agent.
"""

###############################################################################
#                              DATA HELPERS                                   #
###############################################################################

TARGET_REPORT_DATE = "2009-12-31"
TARGET_COST_TYPE = "unvested_stock_awards"
TARGET_AMOUNT = 1.6  # billions
TARGET_PERIOD = 1.3  # years

# Distractor entries ----------------------------------------------------------
OTHER_DATES = [
    "2008-12-31",
    "2010-12-31",
    "2009-06-30",
    "2011-03-31",
]
OTHER_COST_TYPES = {
    "stock_options": 0.8,
    "cash_bonus": 2.1,
    "retirement_benefits": 0.5,
}
OTHER_PERIODS = {
    "stock_options": 2.0,
    "cash_bonus": 0.5,
    "retirement_benefits": 10.0,
}

###############################################################################
#                              DB CREATION                                    #
###############################################################################

def generate_db(path: str):
    # Ensure idempotency ------------------------------------------------------
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Enable foreign keys
    cur.execute("PRAGMA foreign_keys = ON;")

    # Create tables ----------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_date TEXT NOT NULL UNIQUE,
            fiscal_year INTEGER NOT NULL,
            description TEXT
        );

        CREATE TABLE cost_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE unrecognized_costs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL,
            cost_type_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            unit TEXT NOT NULL,
            currency TEXT NOT NULL DEFAULT 'USD',
            notes TEXT,
            FOREIGN KEY(report_id) REFERENCES reports(id) ON DELETE CASCADE,
            FOREIGN KEY(cost_type_id) REFERENCES cost_types(id) ON DELETE CASCADE,
            UNIQUE(report_id, cost_type_id)
        );

        CREATE TABLE recognition_schedules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL,
            cost_type_id INTEGER NOT NULL,
            recognition_period_years REAL NOT NULL,
            methodology TEXT,
            FOREIGN KEY(report_id) REFERENCES reports(id) ON DELETE CASCADE,
            FOREIGN KEY(cost_type_id) REFERENCES cost_types(id) ON DELETE CASCADE,
            UNIQUE(report_id, cost_type_id)
        );
        """
    )

    # Insert cost types -------------------------------------------------------
    def get_or_create_cost_type(name: str) -> int:
        cur.execute("INSERT OR IGNORE INTO cost_types(name) VALUES(?)", (name,))
        cur.execute("SELECT id FROM cost_types WHERE name = ?", (name,))
        return cur.fetchone()[0]

    cost_type_ids = {name: get_or_create_cost_type(name) for name in ([TARGET_COST_TYPE] + list(OTHER_COST_TYPES.keys()))}

    # Helper to insert a report ---------------------------------------------
    def insert_report(date_str: str) -> int:
        fiscal_year = datetime.strptime(date_str, "%Y-%m-%d").year
        cur.execute(
            "INSERT OR IGNORE INTO reports(report_date, fiscal_year, description) VALUES (?, ?, ?)",
            (date_str, fiscal_year, f"Synthetic report for FY{fiscal_year}"),
        )
        cur.execute("SELECT id FROM reports WHERE report_date = ?", (date_str,))
        return cur.fetchone()[0]

    # Insert target report ---------------------------------------------------
    target_report_id = insert_report(TARGET_REPORT_DATE)

    # Insert distractor reports ---------------------------------------------
    other_report_ids = {d: insert_report(d) for d in OTHER_DATES}

    # Insert target cost & schedule -----------------------------------------
    cur.execute(
        """
        INSERT INTO unrecognized_costs (report_id, cost_type_id, amount, unit, notes)
        VALUES (?, ?, ?, ?, ?)
        """,
        (target_report_id, cost_type_ids[TARGET_COST_TYPE], TARGET_AMOUNT, "billion", "Primary data for test question"),
    )

    cur.execute(
        """
        INSERT INTO recognition_schedules (report_id, cost_type_id, recognition_period_years, methodology)
        VALUES (?, ?, ?, ?)
        """,
        (
            target_report_id,
            cost_type_ids[TARGET_COST_TYPE],
            TARGET_PERIOD,
            "Weighted-average period based on historical vesting schedules",
        ),
    )

    # Insert distractor costs & schedules -----------------------------------
    for date_str, report_id in other_report_ids.items():
        # Add the *correct* cost type for other dates with different numbers
        cur.execute(
            "INSERT INTO unrecognized_costs (report_id, cost_type_id, amount, unit) VALUES (?, ?, ?, ?)",
            (report_id, cost_type_ids[TARGET_COST_TYPE], TARGET_AMOUNT * 0.75, "billion"),
        )
        cur.execute(
            "INSERT INTO recognition_schedules (report_id, cost_type_id, recognition_period_years) VALUES (?, ?, ?)",
            (report_id, cost_type_ids[TARGET_COST_TYPE], TARGET_PERIOD + 0.7),
        )

        # Insert other cost types for both target and distractor dates
        for ctype, amt in OTHER_COST_TYPES.items():
            # For variety, store some amounts in millions
            unit = "million" if (report_id + cost_type_ids[ctype]) % 2 == 0 else "billion"
            stored_amount = amt * (1_000 if unit == "million" else 1)
            cur.execute(
                "INSERT INTO unrecognized_costs (report_id, cost_type_id, amount, unit) VALUES (?, ?, ?, ?)",
                (report_id, cost_type_ids[ctype], stored_amount, unit),
            )
            cur.execute(
                "INSERT INTO recognition_schedules (report_id, cost_type_id, recognition_period_years) VALUES (?, ?, ?)",
                (report_id, cost_type_ids[ctype], OTHER_PERIODS[ctype]),
            )

    # Also insert the OTHER cost types for the TARGET report to increase noise
    for ctype, amt in OTHER_COST_TYPES.items():
        unit = "million"
        cur.execute(
            "INSERT INTO unrecognized_costs (report_id, cost_type_id, amount, unit) VALUES (?, ?, ?, ?)",
            (target_report_id, cost_type_ids[ctype], amt * 1_000, unit),
        )
        cur.execute(
            "INSERT INTO recognition_schedules (report_id, cost_type_id, recognition_period_years) VALUES (?, ?, ?)",
            (target_report_id, cost_type_ids[ctype], OTHER_PERIODS[ctype]),
        )

    conn.commit()
    conn.close()

###############################################################################
#                                 CLI                                        #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite database file to create (will be overwritten if exists).",
    )
    args = parser.parse_args()

    generate_db(args.output)


if __name__ == "__main__":
    main()
