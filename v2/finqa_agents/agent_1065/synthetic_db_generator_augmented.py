import argparse
import os
import sqlite3
from pathlib import Path

"""
This augmented database generator creates a significantly richer schema than the
original version.  The information required to ultimately obtain the answer
(the 2013 international plans' expected return rate range) is still present but
now scattered across several related tables and surrounded by additional data
intended to increase the reasoning hops an agent must perform.

Schema overview
---------------
1. plan_scopes
      id          INTEGER  PK
      name        TEXT     (e.g. "International", "US Qualified")

2. plans
      id              INTEGER  PK
      plan_scope_id   INTEGER  FK -> plan_scopes(id)
      plan_name       TEXT      (e.g. "Int_Alpha Pension")
      country_code    TEXT      (ISO-3166 for international plans; NULL otherwise)
      is_active       INTEGER   (0/1 flag)

3. fiscal_years
      id      INTEGER  PK
      year    INTEGER  (e.g. 2013)

4. expected_return_rates
      id              INTEGER  PK
      plan_id         INTEGER  FK -> plans(id)
      fiscal_year_id  INTEGER  FK -> fiscal_years(id)
      low_rate        REAL     (percentage, e.g. 2.25)
      high_rate       REAL     (percentage)

5. currency_rates (completely irrelevant to the question; serves as noise)
      id          INTEGER  PK
      currency    TEXT
      year        INTEGER
      rate_to_usd REAL

Key facts encoded for the task
------------------------------
International plans for fiscal 2013 have the following low/high pairs:
  Int_Alpha  : 2.25 / 2.25
  Int_Beta   : 4.50 / 5.00
  Int_Gamma  : 6.80 / 7.00

From these, the overall minimum low_rate = 2.25 and maximum high_rate = 7.00;
averaging them yields (2.25 + 7.00) / 2 = 4.625 → "4.62%" after rounding.
"""

def create_augmented_database(db_path: str):
    # Start fresh on every run
    db_file = Path(db_path)
    if db_file.exists():
        db_file.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE plan_scopes (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE plans (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_scope_id   INTEGER NOT NULL REFERENCES plan_scopes(id),
            plan_name       TEXT NOT NULL,
            country_code    TEXT,
            is_active       INTEGER NOT NULL -- 1 = active, 0 = frozen/closed
        );

        CREATE TABLE fiscal_years (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER UNIQUE NOT NULL
        );

        CREATE TABLE expected_return_rates (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id         INTEGER NOT NULL REFERENCES plans(id),
            fiscal_year_id  INTEGER NOT NULL REFERENCES fiscal_years(id),
            low_rate        REAL NOT NULL,
            high_rate       REAL NOT NULL
        );

        -- Irrelevant noise table
        CREATE TABLE currency_rates (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            currency    TEXT NOT NULL,
            year        INTEGER NOT NULL,
            rate_to_usd REAL NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Seed reference data
    # ------------------------------------------------------------------
    plan_scopes = [
        ("International",),
        ("US Qualified",),
        ("Domestic Supplemental",),
    ]
    cur.executemany("INSERT INTO plan_scopes(name) VALUES (?);", plan_scopes)

    # Helper: map scope name → id
    cur.execute("SELECT id, name FROM plan_scopes;")
    scope_id_map = {name: sid for sid, name in cur.fetchall()}

    # Fiscal years
    fiscal_years = [(2012,), (2013,), (2014,)]
    cur.executemany("INSERT INTO fiscal_years(year) VALUES (?);", fiscal_years)
    cur.execute("SELECT id, year FROM fiscal_years;")
    fy_id_map = {year: fid for fid, year in cur.fetchall()}

    # Plans
    plans = [
        # International plans
        (scope_id_map["International"], "Int_Alpha Pension", "DE", 1),
        (scope_id_map["International"], "Int_Beta Pension", "JP", 1),
        (scope_id_map["International"], "Int_Gamma Pension", "BR", 1),
        # A closed international plan (noise)
        (scope_id_map["International"], "Int_Delta Pension", "IT", 0),
        # Domestic plans
        (scope_id_map["US Qualified"], "US_Qualified_Main", None, 1),
        (scope_id_map["Domestic Supplemental"], "Domestic_Supp", None, 1),
    ]
    cur.executemany(
        """
        INSERT INTO plans (plan_scope_id, plan_name, country_code, is_active)
        VALUES (?, ?, ?, ?);
        """,
        plans,
    )

    # Map plan name → id
    cur.execute("SELECT id, plan_name FROM plans;")
    plan_id_map = {name: pid for pid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert the critical 2013 expected return data plus lots of filler rows
    # ------------------------------------------------------------------
    expected_rows = [
        # ---- International, fiscal 2013 (critical) ----
        (plan_id_map["Int_Alpha Pension"], fy_id_map[2013], 2.25, 2.25),
        (plan_id_map["Int_Beta Pension"],  fy_id_map[2013], 4.50, 5.00),
        (plan_id_map["Int_Gamma Pension"], fy_id_map[2013], 6.80, 7.00),

        # A closed plan (noise, still International) – not 2013
        (plan_id_map["Int_Delta Pension"], fy_id_map[2012], 3.00, 6.50),

        # Domestic / other years (noise)
        (plan_id_map["US_Qualified_Main"], fy_id_map[2013], 7.50, 7.50),
        (plan_id_map["Domestic_Supp"],     fy_id_map[2014], 3.25, 7.25),
        (plan_id_map["US_Qualified_Main"], fy_id_map[2012], 7.60, 7.60),
    ]
    cur.executemany(
        """
        INSERT INTO expected_return_rates (plan_id, fiscal_year_id, low_rate, high_rate)
        VALUES (?, ?, ?, ?);
        """,
        expected_rows,
    )

    # Some currency rates (irrelevant)
    currency_rows = [
        ("EUR", 2013, 1.33),
        ("JPY", 2013, 0.0102),
        ("BRL", 2013, 0.46),
        ("EUR", 2012, 1.29),
        ("USD", 2013, 1.00),
    ]
    cur.executemany("INSERT INTO currency_rates (currency, year, rate_to_usd) VALUES (?, ?, ?);", currency_rows)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be stored.",
    )
    args = parser.parse_args()

    # Ensure parent directory exists so sqlite can write the file
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    create_augmented_database(args.output)
