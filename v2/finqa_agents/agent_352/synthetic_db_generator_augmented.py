import argparse
import os
import sqlite3
from datetime import datetime
from random import randint, seed


def create_augmented_db(db_path: str):
    """Create a richer synthetic SQLite database modelling the leasing 
    environment.  The schema is deliberately more elaborate than the minimal 
    version so that an agent has to traverse several joins to obtain the 
    required information.

    Core tables
    ------------
    1. fiscal_years       : maps a surrogate *year_id* to the calendar year.
    2. rental_categories  : list of income categories (e.g. base rent, % rent).
    3. rental_amounts     : amount (in thousands of dollars) earned for a
                            given year / category combination.

    Distraction tables
    ------------------
    4. properties         : inventory of properties (not needed for the answer).
    5. tenants            : list of tenants (not needed).
    6. leases             : relationship between tenants and properties.

    The correct answer is still encoded exclusively in *rental_amounts* rows
    belonging to the category named "percentage_rent_on_sales" for fiscal years
    2011 and 2010 (8,482 and 7,912 thousands respectively).
    """

    # Ensure folder exists so SQLite can create the file.
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop all tables if they already exist (idempotent generator).
    cur.executescript(
        """
        DROP TABLE IF EXISTS leases;
        DROP TABLE IF EXISTS tenants;
        DROP TABLE IF EXISTS properties;
        DROP TABLE IF EXISTS rental_amounts;
        DROP TABLE IF EXISTS rental_categories;
        DROP TABLE IF EXISTS fiscal_years;
        """
    )

    # ============== Core tables ==============
    cur.execute(
        """
        CREATE TABLE fiscal_years (
            year_id INTEGER PRIMARY KEY,
            calendar_year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE rental_categories (
            category_id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE rental_amounts (
            amount_id INTEGER PRIMARY KEY,
            year_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            amount_thousands INTEGER NOT NULL,
            FOREIGN KEY (year_id) REFERENCES fiscal_years(year_id),
            FOREIGN KEY (category_id) REFERENCES rental_categories(category_id)
        );
        """
    )

    # ============== Distraction tables ==============
    cur.execute(
        """
        CREATE TABLE properties (
            property_id INTEGER PRIMARY KEY,
            property_name TEXT,
            open_date TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE tenants (
            tenant_id INTEGER PRIMARY KEY,
            tenant_name TEXT,
            industry TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE leases (
            lease_id INTEGER PRIMARY KEY,
            property_id INTEGER,
            tenant_id INTEGER,
            start_date TEXT,
            end_date TEXT,
            FOREIGN KEY(property_id) REFERENCES properties(property_id),
            FOREIGN KEY(tenant_id) REFERENCES tenants(tenant_id)
        );
        """
    )

    # Populate fiscal_years for 2008-2016
    year_rows = [(i + 1, 2008 + i) for i in range(9)]
    cur.executemany(
        "INSERT INTO fiscal_years(year_id, calendar_year) VALUES (?, ?);",
        year_rows,
    )

    # Populate rental_categories
    categories = [
        (1, "fixed_base_rent"),
        (2, "percentage_rent_on_sales"),
        (3, "operating_expense_reimbursement"),
        (4, "other_income"),
    ]
    cur.executemany(
        "INSERT INTO rental_categories(category_id, name) VALUES (?, ?);",
        categories,
    )

    # Helper maps
    year_id_by_year = {cal_year: yid for yid, cal_year in year_rows}
    cat_id_by_name = {name: cid for cid, name in categories}

    # Populate rental_amounts with random but plausible data for distraction
    seed(42)
    for year in range(2008, 2017):
        # Fixed base rent
        cur.execute(
            "INSERT INTO rental_amounts(year_id, category_id, amount_thousands) VALUES (?, ?, ?);",
            (year_id_by_year[year], cat_id_by_name["fixed_base_rent"], randint(100000, 200000)),
        )
        # Expense reimbursement
        cur.execute(
            "INSERT INTO rental_amounts(year_id, category_id, amount_thousands) VALUES (?, ?, ?);",
            (year_id_by_year[year], cat_id_by_name["operating_expense_reimbursement"], randint(20000, 40000)),
        )
        # Other income
        cur.execute(
            "INSERT INTO rental_amounts(year_id, category_id, amount_thousands) VALUES (?, ?, ?);",
            (year_id_by_year[year], cat_id_by_name["other_income"], randint(5000, 15000)),
        )

    # Insert THE critical rows for percentage rent on sales
    percentage_rows = [
        (year_id_by_year[2009], cat_id_by_name["percentage_rent_on_sales"], 8394),
        (year_id_by_year[2010], cat_id_by_name["percentage_rent_on_sales"], 7912),
        (year_id_by_year[2011], cat_id_by_name["percentage_rent_on_sales"], 8482),
        (year_id_by_year[2012], cat_id_by_name["percentage_rent_on_sales"], 9000),  # arbitrary
    ]
    cur.executemany(
        "INSERT INTO rental_amounts(year_id, category_id, amount_thousands) VALUES (?, ?, ?);",
        percentage_rows,
    )

    # Populate distraction tables with a handful of rows
    properties = [
        (1, "Madison Ave Office", "1995-06-01"),
        (2, "Broadway Mall", "2001-09-15"),
        (3, "Hudson Yards Retail", "2015-03-10"),
    ]
    cur.executemany("INSERT INTO properties VALUES (?, ?, ?);", properties)

    tenants = [
        (1, "ACME Corp", "Technology"),
        (2, "Stop & Shop", "Grocery"),
        (3, "XYZ Fashion", "Retail"),
    ]
    cur.executemany("INSERT INTO tenants VALUES (?, ?, ?);", tenants)

    leases_rows = [
        (1, 1, 1, "2010-01-01", "2025-12-31"),
        (2, 2, 2, "2005-05-01", "2020-04-30"),
        (3, 3, 3, "2016-07-01", "2031-06-30"),
    ]
    cur.executemany("INSERT INTO leases VALUES (?, ?, ?, ?, ?);", leases_rows)

    # Commit and close
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented database created at {args.output} ({datetime.now()})")


if __name__ == "__main__":
    main()
