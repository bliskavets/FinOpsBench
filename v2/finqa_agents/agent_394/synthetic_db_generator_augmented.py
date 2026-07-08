import argparse
import sqlite3
import os
import random
from datetime import date, timedelta


"""
This augmented generator builds a richer finance-style database that still
contains the critical ESPP information needed to compute the cash received
from shares purchased by employees in 2009, but hides that information behind
multiple tables and a larger volume of irrelevant (distractor) data.  
The data model is intentionally over-engineered so that an LLM has to chain
multiple tool calls (year –> offering IDs –> shares –> price –> convert to
millions) to recover the single number asked in the question.
"""


# ---------------------------------------------------------------------------
# Helper functions to fabricate pseudo-realistic synthetic data
# ---------------------------------------------------------------------------

random.seed(42)

PERIODS = [
    ("H1", date(1, 6, 1), date(1, 11, 30)),  # June-Nov of the same year
    ("H2", date(1, 12, 1), date(1, 5, 31)),  # Dec-May spanning two CYs
]


def create_employees(cur, n_employees: int = 500):
    cur.execute(
        """
        CREATE TABLE employees (
            employee_id INTEGER PRIMARY KEY,
            name TEXT,
            department TEXT
        );
        """
    )
    departments = ["Finance", "Engineering", "Sales", "HR", "Marketing"]
    rows = [
        (
            i,
            f"Employee_{i}",
            random.choice(departments),
        )
        for i in range(1, n_employees + 1)
    ]
    cur.executemany("INSERT INTO employees VALUES (?,?,?);", rows)


# ---------------------------------------------------------------------------
# Main DB creator
# ---------------------------------------------------------------------------

def create_augmented_finance_db(db_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop potentially existing tables from a previous run
    for tbl in [
        "employees",
        "esp_offering_periods",
        "esp_offering_summary",
        "esp_weighted_prices",
        "currency_rates",
        "dividends",
    ]:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")

    # Employees (pure distractor, but gives realism) ------------------------
    create_employees(cur)

    # ESPP period table ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE esp_offering_periods (
            offering_id INTEGER PRIMARY KEY,
            year INTEGER NOT NULL,
            period TEXT NOT NULL,       -- 'H1' or 'H2'
            start_date TEXT NOT NULL,   -- ISO yyyy-mm-dd
            end_date   TEXT NOT NULL
        );
        """
    )

    # Offering summary with shares purchased per period ---------------------
    cur.execute(
        """
        CREATE TABLE esp_offering_summary (
            offering_id INTEGER PRIMARY KEY,
            shares_purchased INTEGER NOT NULL,
            FOREIGN KEY(offering_id) REFERENCES esp_offering_periods(offering_id)
        );
        """
    )

    # Weighted average prices per full calendar year ------------------------
    cur.execute(
        """
        CREATE TABLE esp_weighted_prices (
            year INTEGER PRIMARY KEY,
            weighted_avg_price REAL NOT NULL -- USD
        );
        """
    )

    # Additional distractor tables ------------------------------------------
    cur.execute(
        """
        CREATE TABLE currency_rates (
            year INTEGER,
            currency TEXT,
            avg_rate REAL,
            PRIMARY KEY(year, currency)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE dividends (
            year INTEGER PRIMARY KEY,
            total_dividends_mil REAL -- in millions USD
        );
        """
    )

    # Populate ESPP data for 2008-2012 (only 2008-2010 are relevant) --------
    esp_year_data = {
        2008: (55_764, 30.08),
        2009: (77_509, 23.91),
        2010: (75_354, 34.16),
        2011: (80_000, 40.00),   # noise
        2012: (85_500, 42.50),   # noise
    }

    offering_rows = []
    summary_rows = []
    offering_id_counter = 1000
    for yr, (shares_total, price) in esp_year_data.items():
        # split shares across the two half-year periods pseudo-randomly
        first_half = shares_total // 2
        second_half = shares_total - first_half
        for idx, (label, p_start, p_end) in enumerate(PERIODS):
            offering_id = offering_id_counter
            offering_id_counter += 1

            # shift template dates into correct absolute dates to make them
            # look real (pure flavour, not used in queries)
            start = p_start.replace(year=yr if label == "H1" else yr)
            end_year = yr if label == "H1" else yr + 1 if label == "H2" and p_end.month < 6 else yr
            end = p_end.replace(year=end_year)

            offering_rows.append(
                (
                    offering_id,
                    yr,
                    label,
                    start.isoformat(),
                    end.isoformat(),
                )
            )

            shares = first_half if idx == 0 else second_half
            summary_rows.append((offering_id, shares))

    cur.executemany(
        "INSERT INTO esp_offering_periods VALUES (?,?,?,?,?);", offering_rows
    )
    cur.executemany(
        "INSERT INTO esp_offering_summary VALUES (?,?);", summary_rows
    )

    price_rows = [(yr, price) for yr, (_, price) in esp_year_data.items()]
    cur.executemany(
        "INSERT INTO esp_weighted_prices VALUES (?,?);", price_rows
    )

    # Populate distractor currency rates & dividends ------------------------
    for yr in range(2006, 2013):
        cur.execute(
            "INSERT INTO currency_rates VALUES (?,?,?);",
            (yr, "EUR", random.uniform(1.10, 1.50)),
        )
        cur.execute(
            "INSERT INTO dividends VALUES (?,?);",
            (yr, random.uniform(0, 500)),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point wrapper for CLI execution
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_finance_db(args.output)