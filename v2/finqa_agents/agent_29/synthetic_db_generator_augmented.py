import argparse
import sqlite3

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a richer SQLite database that models dilutive-securities data in a
more granular fashion than the minimal database.  The schema is deliberately
split across multiple tables so that an agent has to perform several hops in
order to recover the final number.

Schema
======
1. security_types
   • security_type  TEXT PRIMARY KEY
   • description    TEXT

2. dilutive_security_impacts
   • year           INTEGER
   • security_type  TEXT  REFERENCES security_types(security_type)
   • effect         REAL   -- millions of shares
   PRIMARY KEY (year, security_type)

3. weighted_average_shares   (purely distractive for this task)
   • year    INTEGER PRIMARY KEY
   • basic   REAL
   • diluted REAL

Only the rows for 2012-2014 are required to solve the task, but we add a few
extraneous years to increase the search space.
"""

SECURITY_TYPES = [
    ("RSU", "Restricted Stock Units"),
    ("Options", "Employee Stock Options"),
    ("MPK", "Market Performance-based Kicker Units"),
]

# effect (in millions) by year and security type; totals per year are
#   2011 → 0.10
#   2012 → 0.70
#   2013 → 2.10
#   2014 → 0.10
#   2015 → 1.10   (distractor)
IMPACTS = [
    # year, security_type, effect (millions of shares)
    (2011, "RSU", 0.05),
    (2011, "Options", 0.05),
    (2011, "MPK", 0.00),

    (2012, "RSU", 0.30),
    (2012, "Options", 0.40),
    (2012, "MPK", 0.00),

    (2013, "RSU", 0.90),
    (2013, "Options", 1.00),
    (2013, "MPK", 0.20),

    (2014, "RSU", 0.05),
    (2014, "Options", 0.05),
    (2014, "MPK", 0.00),

    (2015, "RSU", 0.20),  # noise
    (2015, "Options", 0.80),
    (2015, "MPK", 0.10),
]

# Weighted-average share counts – included as additional distractions.
SHARE_COUNTS = [
    (2011, 144.8, 144.9),
    (2012, 145.1, 145.8),
    (2013, 156.6, 158.7),
    (2014, 160.2, 160.3),
    (2015, 161.0, 162.1),
]

def create_database(path: str):
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Safety: drop tables if they already exist so the script is idempotent.
    cur.executescript(
        """
        DROP TABLE IF EXISTS dilutive_security_impacts;
        DROP TABLE IF EXISTS security_types;
        DROP TABLE IF EXISTS weighted_average_shares;
        """
    )

    # Create tables
    cur.execute(
        """
        CREATE TABLE security_types (
            security_type TEXT PRIMARY KEY,
            description   TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE dilutive_security_impacts (
            year          INTEGER,
            security_type TEXT REFERENCES security_types(security_type),
            effect        REAL,
            PRIMARY KEY (year, security_type)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE weighted_average_shares (
            year    INTEGER PRIMARY KEY,
            basic   REAL,
            diluted REAL
        )
        """
    )

    # Populate tables
    cur.executemany(
        "INSERT INTO security_types (security_type, description) VALUES (?, ?)",
        SECURITY_TYPES,
    )

    cur.executemany(
        "INSERT INTO dilutive_security_impacts (year, security_type, effect) VALUES (?, ?, ?)",
        IMPACTS,
    )

    cur.executemany(
        "INSERT INTO weighted_average_shares (year, basic, diluted) VALUES (?, ?, ?)",
        SHARE_COUNTS,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the SQLite file will be written"
    )
    args = parser.parse_args()
    create_database(args.output)

if __name__ == "__main__":
    main()