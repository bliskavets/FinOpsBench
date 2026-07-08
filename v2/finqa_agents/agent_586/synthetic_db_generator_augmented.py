import argparse
import os
import sqlite3
from random import uniform, choice, randint
import re

"""
Augmented synthetic-database generator (fixed version).

The previous version raised a `ValueError` because it attempted to coerce the
last four characters of a facility name to an `int` assuming they were the
four-digit year (e.g. "2004").  Some names, however, end with a parenthesis so
`name[-4:]` could be something like "003)" – not a valid integer.

This version extracts the **first** 4-digit sequence that appears in the name
using a regular expression.  If none is found we fall back to a random year in
the plausible range 2000-2010.
"""

################################################################################
#                             Schema definition                                #
################################################################################

def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        DROP TABLE IF EXISTS facilities;
        DROP TABLE IF EXISTS facility_metrics;
        DROP TABLE IF EXISTS use_of_proceeds;

        CREATE TABLE facilities (
            id            INTEGER PRIMARY KEY,
            facility_name TEXT    NOT NULL,
            closing_date  TEXT    NOT NULL,   -- ISO-8601
            credit_type   TEXT    NOT NULL
        );

        CREATE TABLE facility_metrics (
            id              INTEGER PRIMARY KEY,
            facility_id     INTEGER NOT NULL REFERENCES facilities(id),
            metric_name     TEXT    NOT NULL,
            metric_value_mn REAL    NOT NULL
        );

        CREATE TABLE use_of_proceeds (
            id              INTEGER PRIMARY KEY,
            facility_id     INTEGER NOT NULL REFERENCES facilities(id),
            category        TEXT    NOT NULL,
            amount_mn       REAL    NOT NULL
        );
        """
    )
    conn.commit()

################################################################################
#                           Insert helpers                                     #
################################################################################

def _insert_facility(conn, name: str, date_str: str, credit_type: str) -> int:
    cur = conn.execute(
        """
        INSERT INTO facilities (facility_name, closing_date, credit_type)
        VALUES (?, ?, ?);
        """,
        (name, date_str, credit_type),
    )
    return cur.lastrowid


def _insert_metric(conn, facility_id: int, metric_name: str, value: float) -> None:
    conn.execute(
        """
        INSERT INTO facility_metrics (facility_id, metric_name, metric_value_mn)
        VALUES (?, ?, ?);
        """,
        (facility_id, metric_name, value),
    )


def _insert_use(conn, facility_id: int, category: str, value: float) -> None:
    conn.execute(
        """
        INSERT INTO use_of_proceeds (facility_id, category, amount_mn)
        VALUES (?, ?, ?);
        """,
        (facility_id, category, value),
    )

################################################################################
#                  Seed the **ground-truth** May-2004 facility                 #
################################################################################

def seed_may_2004(conn: sqlite3.Connection) -> None:
    fac_id = _insert_facility(
        conn,
        "Senior Secured Credit Facility (May 2004)",
        "2004-05-25",
        "Term Loan B",
    )

    # Metric – net proceeds
    _insert_metric(conn, fac_id, "net_proceeds", 685.5)

    # Use of proceeds
    _insert_use(conn, fac_id, "repay previous credit facility", 670.0)
    _insert_use(conn, fac_id, "general corporate purposes", 15.5)
    _insert_use(conn, fac_id, "share repurchase program", 0.0)

################################################################################
#                      Seed extra (irrelevant) facilities                      #
################################################################################

IRRELEVANT_NAMES = [
    "Revolving Credit Facility (Jan 2003)",
    "Convertible Notes (Aug 2004)",
    "Senior Notes (Oct 2004)",
    "Equipment Lease Facility (Jun 2005)",
    "Project Financing Facility (Mar 2006)",
]

CREDIT_TYPES = [
    "Revolver",
    "Term Loan A",
    "Term Loan B",
    "Senior Notes",
    "Convertible Notes",
]

YEAR_PATTERN = re.compile(r"(\d{4})")

def _extract_year(name: str) -> int:
    """Return the *first* 4-digit year found in `name`.  If none present, random."""
    m = YEAR_PATTERN.search(name)
    if m:
        return int(m.group(1))
    # Fallback – use a plausible random year to keep data realistic
    return randint(2000, 2010)

def seed_irrelevant(conn: sqlite3.Connection) -> None:
    for name in IRRELEVANT_NAMES:
        year = _extract_year(name)
        month = randint(1, 12)
        day = randint(1, 28)
        date_str = f"{year:04d}-{month:02d}-{day:02d}"

        fac_id = _insert_facility(conn, name, date_str, choice(CREDIT_TYPES))

        # Metrics – net proceeds and a leverage ratio as clutter
        net = round(uniform(100.0, 1500.0), 1)
        _insert_metric(conn, fac_id, "net_proceeds", net)
        _insert_metric(conn, fac_id, "leverage_ratio", round(uniform(1.0, 6.0), 2))

        # Generate 1-3 fake use-of-proceeds rows
        use_categories = [
            "fund acquisition",
            "capex",
            "working capital",
            "debt repayment",
            "unallocated",
        ]
        remaining = net
        for cat in use_categories[: randint(1, 3)]:
            amt = round(uniform(10.0, max(10.0, remaining / 2)), 1)
            remaining = max(0.0, remaining - amt)
            _insert_use(conn, fac_id, cat, amt)

        if remaining > 0:
            _insert_use(conn, fac_id, "miscellaneous", round(remaining, 1))

################################################################################
#                                   Main                                       #
################################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written"
    )
    args = parser.parse_args()

    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Recreate DB from scratch for idempotency
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_may_2004(conn)
        seed_irrelevant(conn)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
