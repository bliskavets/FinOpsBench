import argparse
import sqlite3
from pathlib import Path

"""synthetic_db_generator_augmented.py

This augmented generator creates a richer, noisier SQLite database that still
contains all the information required to compute the net change in Synopsys’
goodwill & intangible-assets balance between the fiscal years ending
31-Oct-2010 and 31-Oct-2011, but scatters that information across several
related tables and mixes it with data for other (irrelevant) companies and
components.

Schema overview (all amounts are in thousands of USD):

1. companies
   - company_id  INTEGER  PRIMARY KEY
   - ticker      TEXT     (unique identifier)
   - name        TEXT

2. fiscal_years
   - fy_id       INTEGER  PRIMARY KEY
   - company_id  INTEGER  REFERENCES companies(company_id)
   - year        INTEGER  (e.g., 2010, 2011)
   - reporting_date TEXT  (ISO date string, always 31-10-YYYY for simplicity)

3. balance_components
   - component_id INTEGER PRIMARY KEY
   - fy_id        INTEGER REFERENCES fiscal_years(fy_id)
   - component    TEXT    (e.g., 'opening_balance', 'additions',
                           'other_adjustments', 'closing_balance')
   - amount_thousands INTEGER

Only the rows where component = 'closing_balance' are actually necessary for
the target task, but the DB includes several other components and companies to
increase the search space.
"""

def create_augmented_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---- Drop existing objects if they already exist (idempotency) ---- #
    cur.executescript(
        """
        DROP TABLE IF EXISTS balance_components;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS companies;
        """
    )

    # ---- Create tables ---- #
    cur.execute(
        """
        CREATE TABLE companies (
            company_id   INTEGER PRIMARY KEY,
            ticker       TEXT UNIQUE NOT NULL,
            name         TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fiscal_years (
            fy_id         INTEGER PRIMARY KEY,
            company_id    INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            reporting_date TEXT NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE balance_components (
            component_id      INTEGER PRIMARY KEY,
            fy_id             INTEGER NOT NULL,
            component         TEXT NOT NULL,
            amount_thousands  INTEGER NOT NULL,
            FOREIGN KEY (fy_id) REFERENCES fiscal_years(fy_id)
        );
        """
    )

    # ---- Insert companies ---- #
    companies = [
        (1, "SNPS", "Synopsys, Inc."),
        (2, "ACME", "Acme Corp."),
        (3, "XYZ", "XYZ Technologies")
    ]
    cur.executemany(
        "INSERT INTO companies (company_id, ticker, name) VALUES (?, ?, ?);",
        companies,
    )

    # ---- Insert fiscal years for each company ---- #
    fy_rows = []
    fy_id_counter = 1
    for company_id, years in [
        (1, [2010, 2011, 2012]),
        (2, [2010, 2011]),
        (3, [2011, 2012]),
    ]:
        for yr in years:
            fy_rows.append((fy_id_counter, company_id, yr, f"{yr}-10-31"))
            fy_id_counter += 1

    cur.executemany(
        "INSERT INTO fiscal_years (fy_id, company_id, year, reporting_date) VALUES (?,?,?,?);",
        fy_rows,
    )

    # Map (company_id, year) ---> fy_id for convenience
    cur.execute("SELECT fy_id, company_id, year FROM fiscal_years;")
    fy_lookup = {(row[1], row[2]): row[0] for row in cur.fetchall()}

    # ---- Insert balance components ---- #
    balance_components = []

    # Synopsys (company_id = 1)
    snps_data = {
        2010: dict(
            opening_balance=1_200_000,
            additions=30_717,
            other_adjustments=-7_274,
            closing_balance=1_265_843,
        ),
        2011: dict(
            opening_balance=1_265_843,
            additions=45_000,  # irrelevant, made-up
            other_adjustments=-21_557,
            closing_balance=1_289_286,
        ),
        2012: dict(
            opening_balance=1_289_286,
            additions=687_195,
            other_adjustments=506,
            closing_balance=1_976_987,
        ),
    }
    for year, comps in snps_data.items():
        fy_id = fy_lookup[(1, year)]
        for comp_name, amount in comps.items():
            balance_components.append((fy_id, comp_name, amount))

    # Insert a bunch of noise for other companies
    import random
    random.seed(42)

    for company_id in (2, 3):
        for year in (2010, 2011, 2012):
            if (company_id, year) not in fy_lookup:
                continue  # skip if FY row not created for that combo
            fy_id = fy_lookup[(company_id, year)]
            for comp_name in (
                "opening_balance",
                "additions",
                "other_adjustments",
                "closing_balance",
            ):
                amount = random.randint(50_000, 2_000_000)
                balance_components.append((fy_id, comp_name, amount))

    # Bulk insert balance components
    cur.executemany(
        "INSERT INTO balance_components (fy_id, component, amount_thousands) VALUES (?,?,?);",
        balance_components,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database with multiple tables.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite database should be saved.",
    )
    args = parser.parse_args()

    create_augmented_database(Path(args.output))
