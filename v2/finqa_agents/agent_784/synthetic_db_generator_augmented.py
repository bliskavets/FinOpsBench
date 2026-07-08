import argparse
import sqlite3
from typing import List


###############################################
# Helper utilities
###############################################

def split_amount_into_months(total: int) -> List[float]:
    """Deterministically split an annual amount into 12 monthly figures.

    The algorithm distributes the *integer* part of *total* as evenly as
    possible across the 12 months, putting the extra 1-unit remainders into the
    earliest months.  For example, 311 will be split into
    [26, 26, 26, 26, 26, 26, 26, 26, 26, 25, 25, 25] (sum = 311).
    """
    base = total // 12
    remainder = total - base * 12
    months = [float(base + 1) if i < remainder else float(base) for i in range(12)]
    return months


###############################################
# Database creation logic
###############################################

def create_db(db_path: str):
    """Create an augmented SQLite database with richer financial data."""

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Clean up any existing artefacts
    cur.executescript(
        """
        DROP TABLE IF EXISTS interest_income_monthly;
        DROP TABLE IF EXISTS income_statement_items;
        DROP TABLE IF EXISTS financial_years;
        """
    )

    # Master list of fiscal years that appear in the synthetic report
    cur.execute(
        """
        CREATE TABLE financial_years(
            year INTEGER PRIMARY KEY,
            net_sales_billion REAL,
            notes TEXT
        )
        """
    )

    # Detailed monthly interest-income figures
    cur.execute(
        """
        CREATE TABLE interest_income_monthly(
            year INTEGER,
            month INTEGER,            -- 1-based index (1 = January)
            amount_million REAL,
            PRIMARY KEY(year, month),
            FOREIGN KEY(year) REFERENCES financial_years(year)
        )
        """
    )

    # Additional income-statement items (to act as distractors)
    cur.execute(
        """
        CREATE TABLE income_statement_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER,
            item_name TEXT,
            amount_million REAL,
            FOREIGN KEY(year) REFERENCES financial_years(year)
        )
        """
    )

    ############################################################
    # Populate tables with both relevant and irrelevant records
    ############################################################

    # 1. Insert financial-year metadata – including an extra year to increase noise
    fy_rows = [
        (2008, 324.7, "Baseline year in management discussion."),
        (2009, 429.0, "First uptick in global smartphone demand."),
        (2010, 652.3, "Record sales following flagship launch."),
        (2011, 812.9, "Irrelevant future year included as distractor."),
    ]
    cur.executemany(
        "INSERT INTO financial_years(year, net_sales_billion, notes) VALUES (?, ?, ?)",
        fy_rows,
    )

    # 2. Insert monthly interest-income figures for the four years
    annual_interest_income = {
        2008: 653,
        2009: 407,
        2010: 311,
        2011: 500,  # distractor value not required for the answer
    }
    for yr, total in annual_interest_income.items():
        months = split_amount_into_months(total)
        cur.executemany(
            "INSERT INTO interest_income_monthly(year, month, amount_million) VALUES (?, ?, ?)",
            [(yr, m + 1, amt) for m, amt in enumerate(months)],
        )

    # 3. Insert miscellaneous income-statement items (noise)
    misc_items = [
        (2008, "dividend_income", 35),
        (2008, "capital_gains", 120),
        (2009, "dividend_income", 40),
        (2009, "marketing_expense", -510),
        (2010, "foreign_exchange_gain", 22),
        (2010, "marketing_expense", -705),
        (2011, "dividend_income", 55),
        (2011, "capital_gains", 150),
    ]
    cur.executemany(
        "INSERT INTO income_statement_items(year, item_name, amount_million) VALUES (?, ?, ?)",
        misc_items,
    )

    conn.commit()
    conn.close()


###############################################
# CLI entry-point
###############################################

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
