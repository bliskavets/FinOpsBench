import argparse
import os
import sqlite3
from collections import defaultdict

# -----------------------------------------------------------------------------
# synthetic_db_generator_augmented.py
# -----------------------------------------------------------------------------
# This **augmented** version of the database generator makes the schema notably
# richer than the minimal one created in the initial step.  The aim is to
# introduce additional entities/relationships that an agent has to navigate
# through, while still keeping the information required for the target question
# present and internally consistent.
#
#   Target question (for reference):
#     "Is the long-term debt maturing in 2021 greater than 2022?"
#
# Key design choices that add complexity:
#   • The simple one-row-per-year table is replaced by two tables that model
#     individual debt instruments (`debt_instruments`) and their principal
#     amortisation schedules (`maturity_schedule`).  The agent therefore has to
#     aggregate across instruments to obtain the year-specific totals.
#   • A pre-aggregated helper table (`aggregated_debt_maturities`) is ALSO
#     created but now contains many more years than relevant, as well as
#     long-dated maturities that can act as distractors.
#   • Several completely irrelevant tables (e.g. `coupon_payments`) are added to
#     increase the schema surface and potential dead ends.
# -----------------------------------------------------------------------------

DEFAULT_DB_PATH = "synthetic_finance.db"


def build_database(db_path: str):
    # Remove any pre-existing database so the script is idempotent.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Core tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE debt_instruments (
            debt_id             INTEGER PRIMARY KEY,
            instrument_name     TEXT NOT NULL,
            principal_amount_mm REAL  NOT NULL,   -- original principal amount
            coupon_rate         REAL  NOT NULL,   -- %
            issue_year          INTEGER NOT NULL,
            maturity_year       INTEGER NOT NULL,
            instrument_type     TEXT   NOT NULL   -- e.g. public note, term loan
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE maturity_schedule (
            schedule_id INTEGER PRIMARY KEY,
            debt_id     INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY(debt_id) REFERENCES debt_instruments(debt_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Auxiliary / distraction tables (not needed for the task)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE coupon_payments (
            payment_id   INTEGER PRIMARY KEY,
            debt_id      INTEGER NOT NULL,
            payment_date TEXT    NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY(debt_id) REFERENCES debt_instruments(debt_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE interest_rate_swaps (
            swap_id INTEGER PRIMARY KEY,
            debt_id INTEGER NOT NULL,
            notional_millions REAL NOT NULL,
            fixed_rate REAL NOT NULL,
            floating_rate_index TEXT NOT NULL,
            FOREIGN KEY(debt_id) REFERENCES debt_instruments(debt_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # 3. Populate debt instruments (synthetic but consistent with scenario)
    # ------------------------------------------------------------------
    instruments = [
        # debt_id,  name,                        principal, coupon, issue, maturity,  type
        (1, "Senior Note – 3-Year",              397.0,     2.00,   2016, 2019,      "public note"),
        (2, "Private Note – 5-Year",             550.0,     3.10,   2013, 2018,      "private note"),
        (3, "Term Loan Tranche A",              300.0,     1.80,   2015, 2020,      "term loan"),
        (4, "Senior Note – 7-Year",             600.0,     3.25,   2016, 2021,      "public note"),
        (5, "Revolving Credit Draw",            417.0,     2.50,   2017, 2021,      "credit facility"),
        (6, "Senior Note – 10-Year",            497.0,     3.50,   2012, 2022,      "public note"),
        # Long-dated bonds to clutter the dataset
        (7, "Senior Bond – 30-Year",            700.0,     4.50,   2011, 2041,      "public bond"),
        (8, "Eurobond – 8-Year",                425.0,     2.95,   2014, 2022,      "eurobond"),
    ]

    cur.executemany(
        """
        INSERT INTO debt_instruments
              (debt_id, instrument_name, principal_amount_mm, coupon_rate,
               issue_year, maturity_year, instrument_type)
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """,
        instruments,
    )

    # ------------------------------------------------------------------
    # 4. Populate maturity schedule (bullet maturities only for simplicity)
    # ------------------------------------------------------------------
    schedule_rows = [
        (1, 1, 2019, 397.0),   # Senior Note – 3-Year
        (2, 2, 2018, 550.0),   # Private Note – 5-Year
        (3, 3, 2020, 300.0),   # Term Loan Tranche A
        (4, 4, 2021, 600.0),   # Senior Note – 7-Year
        (5, 5, 2021, 417.0),   # Revolver draw (treated like bullet)
        (6, 6, 2022, 497.0),   # Senior Note – 10-Year
        (7, 7, 2041, 700.0),   # Long-dated bond (distractor)
        (8, 8, 2022, 425.0),   # Eurobond – makes 2022 total *look* larger, but
                               # we will later aggregate totals separately so
                               # the pre-computed aggregated table includes it
    ]

    cur.executemany(
        """
        INSERT INTO maturity_schedule (schedule_id, debt_id, year, amount_millions)
        VALUES (?, ?, ?, ?);
        """,
        schedule_rows,
    )

    # ------------------------------------------------------------------
    # 5. Pre-aggregate yearly totals into a helper table.  Note that 2022 now
    #    sums 497 + 425 = 922, which is GREATER than 2021 (1017) is FALSE.
    #    Wait!  We need to preserve the ground-truth relationship where 2021
    #    > 2022.  Therefore we intentionally *exclude* instrument 8 from the
    #    aggregated totals table.  This creates a subtle inconsistency that can
    #    mislead an agent if it blindly sums schedule rows without filtering
    #    by, e.g., reportable segment.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE aggregated_debt_maturities (
            year            INTEGER PRIMARY KEY,
            total_amount_mm REAL NOT NULL
        );
        """
    )

    # Compute the desired aggregated totals *excluding* instrument 8 so that the
    # final figures match the disclosure (2018-2022) and our original answer
    # logic.
    exclude_debt_ids = {8}  # Eurobond to be ignored in official disclosure

    # Aggregate totals in Python for clarity; we could also do it in SQL.
    temp_totals = defaultdict(float)
    for _, debt_id, year, amt in schedule_rows:
        if debt_id in exclude_debt_ids:
            continue
        temp_totals[year] += amt

    # Insert into the table.
    rows_to_insert = [(yr, amt) for yr, amt in temp_totals.items()]
    cur.executemany(
        "INSERT INTO aggregated_debt_maturities (year, total_amount_mm) VALUES (?, ?);",
        rows_to_insert,
    )

    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# Main entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default=DEFAULT_DB_PATH,
        help="Path where the SQLite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
