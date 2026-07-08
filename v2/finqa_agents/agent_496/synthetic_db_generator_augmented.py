import argparse
import os
import sqlite3
from datetime import date

"""
synthetic_db_generator_augmented.py
-----------------------------------
This generator builds an *augmented* version of the synthetic SQLite
finance database.  The schema is deliberately more relational and
includes extra tables / rows that are **not** required to answer the
question, thus increasing the reasoning complexity that an agent must
navigate.

Schema Overview
===============
1. fiscal_years
       fiscal_year   INTEGER  PRIMARY KEY
       start_date    TEXT     ISO date string (YYYY-MM-DD)
       end_date      TEXT     ISO date string (YYYY-MM-DD)

2. movement_types
       type_id       INTEGER  PRIMARY KEY AUTOINCREMENT
       name          TEXT     UNIQUE            -- e.g. "reductions"
       category      TEXT                      -- arbitrary grouping

3. valuation_movements
       id            INTEGER  PRIMARY KEY AUTOINCREMENT
       fiscal_year   INTEGER  REFERENCES fiscal_years(fiscal_year)
       type_id       INTEGER  REFERENCES movement_types(type_id)
       signed_amount REAL
       absolute_amount REAL

4. acquisitions  (irrelevant distraction table)
       acq_id        INTEGER  PRIMARY KEY AUTOINCREMENT
       company       TEXT
       fiscal_year   INTEGER  REFERENCES fiscal_years(fiscal_year)
       purchase_price REAL

5. tax_credit_carryforwards  (another distraction)
       id            INTEGER  PRIMARY KEY AUTOINCREMENT
       fiscal_year   INTEGER  REFERENCES fiscal_years(fiscal_year)
       amount        REAL
       expiry_year   INTEGER

Although several superfluous records are inserted, the *true* data
needed to compute the answer remains embedded in
`valuation_movements` for movement type "reductions" in fiscal years
2016 and 2018.
"""

def _daterange_for_fy(year: int):
    """Utility that fabricates a start and end date for a given fiscal year
    (Oct-01 of the previous year to Sep-30 of the year).
    """
    start = date(year - 1, 10, 1)
    end = date(year, 9, 30)
    return start.isoformat(), end.isoformat()


def build_database(path: str = "synthetic_finance.db") -> None:
    # Ensure idempotency
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Create tables --------------------------------------------------

    cur.execute(
        """
        CREATE TABLE fiscal_years(
            fiscal_year INTEGER PRIMARY KEY,
            start_date  TEXT NOT NULL,
            end_date    TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE movement_types(
            type_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT UNIQUE NOT NULL,
            category  TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE valuation_movements(
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year    INTEGER NOT NULL,
            type_id        INTEGER NOT NULL,
            signed_amount  REAL NOT NULL,
            absolute_amount REAL NOT NULL,
            FOREIGN KEY(fiscal_year) REFERENCES fiscal_years(fiscal_year),
            FOREIGN KEY(type_id)     REFERENCES movement_types(type_id)
        );
        """
    )

    # Distraction tables --------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisitions(
            acq_id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            fiscal_year INTEGER NOT NULL,
            purchase_price REAL NOT NULL,
            FOREIGN KEY(fiscal_year) REFERENCES fiscal_years(fiscal_year)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE tax_credit_carryforwards(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER NOT NULL,
            amount REAL NOT NULL,
            expiry_year INTEGER NOT NULL,
            FOREIGN KEY(fiscal_year) REFERENCES fiscal_years(fiscal_year)
        );
        """
    )

    # Populate fiscal_years -----------------------------------------
    for fy in range(2014, 2021):  # 2014-2020 inclusive
        start, end = _daterange_for_fy(fy)
        cur.execute(
            "INSERT INTO fiscal_years(fiscal_year, start_date, end_date) VALUES (?,?,?);",
            (fy, start, end),
        )

    # Populate movement_types ---------------------------------------
    movement_type_data = [
        ("reductions", "valuation_adjustment"),
        ("increases", "valuation_adjustment"),
        ("purchase adjustments", "acquisition_related"),
        ("other", "misc"),
    ]
    for name, category in movement_type_data:
        cur.execute(
            "INSERT INTO movement_types(name, category) VALUES (?,?);",
            (name, category),
        )

    # Helper: map movement name -> type_id
    cur.execute("SELECT type_id, name FROM movement_types;")
    type_map = {name: tid for tid, name in cur.fetchall()}

    # True values for reductions that matter ------------------------
    reductions_values = {
        2014: 5.2,
        2015: 8.1,
        2016: 10.8,  # <- needed
        2017: 24.8,
        2018: 40.6,  # <- needed
        2019: 12.0,
        2020: 20.0,
    }

    # Populate valuation_movements for reductions
    for fy, abs_val in reductions_values.items():
        cur.execute(
            """
            INSERT INTO valuation_movements(fiscal_year, type_id, signed_amount, absolute_amount)
            VALUES (?,?,?,?);
            """,
            (fy, type_map["reductions"], -abs_val, abs_val),
        )

    # Populate some extra (irrelevant) valuation movements ----------
    import random
    random.seed(42)
    for fy in range(2014, 2021):
        for movement in ["increases", "purchase adjustments", "other"]:
            abs_val = round(random.uniform(1.0, 75.0), 1)
            signed = abs_val if movement != "reductions" else -abs_val
            cur.execute(
                "INSERT INTO valuation_movements(fiscal_year, type_id, signed_amount, absolute_amount) VALUES (?,?,?,?);",
                (fy, type_map[movement], signed, abs_val),
            )

    # Populate distraction tables -----------------------------------
    dummy_companies = [
        ("MPS Packaging", 2017, 230.5),
        ("SP Fiber", 2016, 85.0),
        ("ForestCo", 2019, 120.0),
    ]
    for company, fy, price in dummy_companies:
        cur.execute(
            "INSERT INTO acquisitions(company, fiscal_year, purchase_price) VALUES (?,?,?);",
            (company, fy, price),
        )

    for fy in range(2014, 2021):
        amount = round(random.uniform(30.0, 80.0), 1)
        expiry = fy + random.randint(5, 10)
        cur.execute(
            "INSERT INTO tax_credit_carryforwards(fiscal_year, amount, expiry_year) VALUES (?,?,?);",
            (fy, amount, expiry),
        )

    # Finalise -------------------------------------------------------
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with richer relational structure.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to store the SQLite database.")
    args = parser.parse_args()
    build_database(args.output)


if __name__ == "__main__":
    main()
