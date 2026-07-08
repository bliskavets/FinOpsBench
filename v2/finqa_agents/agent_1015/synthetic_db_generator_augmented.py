import argparse
import os
import sqlite3
from datetime import datetime
from random import randint, choice, uniform

"""
This augmented database generator builds on the minimal version but
introduces additional, intentionally distracting tables and rows so that
an autonomous agent must follow a multi-step reasoning chain to reach
just the three numbers that matter for the question.  Only a subset of
rows are actually relevant to the correct answer; the rest exist to make
the environment richer and more deceptive.
"""

def create_database(db_path: str):
    # Ensure repeatability by removing any existing file first
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table: audits – catalogue of every audit faced by the company
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE audits (
            audit_id        INTEGER PRIMARY KEY,
            tax_year_start  INTEGER,
            tax_year_end    INTEGER,
            jurisdiction    TEXT,
            description     TEXT,
            settled_fy      INTEGER        -- fiscal year in which it was settled
        );
        """
    )

    # Insert a handful of audits
    audits_data = [
        (1, 2003, 2004, "US Federal", "2003-2004 IRS audit (favourable)", 2010),
        (2, 2006, 2007, "State", "2006-2007 State audit (unfavourable)", 2011),
        (3, 2008, 2009, "Foreign", "2008-2009 Foreign audit (pending)", None),
        (4, 2012, 2013, "US Federal", "2012-2013 routine audit", 2016),
    ]
    cur.executemany(
        "INSERT INTO audits (audit_id, tax_year_start, tax_year_end, jurisdiction, description, settled_fy) VALUES (?, ?, ?, ?, ?, ?);",
        audits_data,
    )

    # ------------------------------------------------------------------
    # Table: fin48_reserve_adjustments – every FIN-48 reserve movement
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE fin48_reserve_adjustments (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            audit_id      INTEGER,
            adjustment_dt TEXT,          -- ISO-date string
            adjustment_type TEXT,        -- 'add','release','reclass', etc.
            amount_thousand INTEGER,     -- POSITIVE numbers regardless of debit/credit semantics
            FOREIGN KEY (audit_id) REFERENCES audits(audit_id)
        );
        """
    )

    # Insert the relevant reserve release (the number that matters)
    cur.execute(
        """
        INSERT INTO fin48_reserve_adjustments (audit_id, adjustment_dt, adjustment_type, amount_thousand)
        VALUES (1, '2010-06-30', 'release', 12356);
        """
    )

    # …and a bunch of noise adjustments
    noise_fin48 = [
        (2, "2011-08-15", "release", 2200),
        (2, "2011-12-31", "add", 1800),
        (4, "2016-05-10", "release", 7500),
        (4, "2015-09-01", "add", 5000),
    ]
    cur.executemany(
        "INSERT INTO fin48_reserve_adjustments (audit_id, adjustment_dt, adjustment_type, amount_thousand) VALUES (?, ?, ?, ?);",
        noise_fin48,
    )

    # ------------------------------------------------------------------
    # Table: interest_accruals – per-audit interest calculations
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE interest_accruals (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            audit_id         INTEGER,
            accrual_dt       TEXT,
            interest_type    TEXT,            -- 'accrued','reversal', etc.
            amount_thousand  INTEGER,
            FOREIGN KEY (audit_id) REFERENCES audits(audit_id)
        );
        """
    )

    # Insert the important accrued interest for audit_id = 1
    cur.execute(
        """
        INSERT INTO interest_accruals (audit_id, accrual_dt, interest_type, amount_thousand)
        VALUES (1, '2010-06-30', 'accrued_interest_related', 10591);
        """
    )

    # Irrelevant interest rows
    noise_interest = [
        (2, "2011-07-01", "accrued_interest_related", 3120),
        (2, "2012-01-15", "reversal", 800),
        (3, "2014-03-20", "accrued_interest_related", 4590),
    ]
    cur.executemany(
        "INSERT INTO interest_accruals (audit_id, accrual_dt, interest_type, amount_thousand) VALUES (?, ?, ?, ?);",
        noise_interest,
    )

    # ------------------------------------------------------------------
    # Table: year_interest_penalties – company-wide annual interest & penalty summary
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE year_interest_penalties (
            id                            INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year                  INTEGER,
            net_interest_penalty_thousand INTEGER -- Signed: negative = benefit
        );
        """
    )

    # Populate several fiscal years, including the key 2010 figure
    year_rows = [
        (2010, -9938),  # BENEFIT (the absolute value 9,938 is required)
        (2009, 1563),
        (2008, 2446),
        (2011, 2170),
        (2012, -1200),
        (2013, 3400),
    ]
    cur.executemany(
        "INSERT INTO year_interest_penalties (fiscal_year, net_interest_penalty_thousand) VALUES (?, ?);",
        year_rows,
    )

    # ------------------------------------------------------------------
    # Additional decoy table: tax_credit_carryforwards (never needed)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE tax_credit_carryforwards (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            credit_type        TEXT,
            amount_thousand    INTEGER,
            expiration_year    INTEGER
        );
        """
    )

    decoy_credits = [
        ("foreign_tax", 55026, 2014),
        ("amt", 41693, None),
    ]
    cur.executemany(
        "INSERT INTO tax_credit_carryforwards (credit_type, amount_thousand, expiration_year) VALUES (?, ?, ?);",
        decoy_credits,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
