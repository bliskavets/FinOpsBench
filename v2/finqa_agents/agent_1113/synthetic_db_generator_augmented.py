import argparse
import sqlite3
from pathlib import Path
from random import randint, uniform

###########################################################
# Synthetic *augmented* database generator
# ---------------------------------------------------------
# The goal of this module is to create a richer / noisier   
# environment while still keeping the data that is required
# to answer the question hidden in-between several hops.    
###########################################################

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # -------------- CORE TABLES -----------------
    # 1. Master data for company properties (many different assets)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS properties (
            property_id          INTEGER PRIMARY KEY,
            category             TEXT NOT NULL,   -- e.g. proved / unproved / mid-stream …
            resource_type        TEXT NOT NULL,   -- oil & gas / infrastructure / etc.
            description          TEXT
        );
        """
    )

    # 2. Carrying amounts per property & year (in million USD)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS property_carrying_amounts (
            property_id      INTEGER NOT NULL,
            year             INTEGER NOT NULL,
            carrying_million REAL    NOT NULL,
            PRIMARY KEY (property_id, year),
            FOREIGN KEY (property_id) REFERENCES properties(property_id)
        );
        """
    )

    # 3. Asset-retirement-obligation roll-forward – split into components
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS aro_components (
            year         INTEGER NOT NULL,
            component    TEXT    NOT NULL,   -- beginning / additions / accretion / …
            amount_thousand REAL NOT NULL,
            PRIMARY KEY (year, component)
        );
        """
    )

    # -------------- DISTRACTOR / NOISE TABLES --------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS commodity_prices (
            year      INTEGER,
            commodity TEXT,
            avg_price REAL,
            PRIMARY KEY (year, commodity)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_transactions (
            id            INTEGER PRIMARY KEY,
            year          INTEGER,
            shares_issued INTEGER,
            proceeds_million REAL
        );
        """
    )

    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ------- properties
    properties = [
        # The *critical* asset – the only one we actually need
        (1, "proved", "oil & gas", "Proved oil & gas properties – domestic"),
        # Additional noise assets
        (2, "unproved", "oil & gas", "Unproved exploration acreage"),
        (3, "proved", "international", "International proved oil & gas"),
        (4, "midstream", "infrastructure", "Pipeline & processing facilities"),
        (5, "renewables", "wind", "Wind farm development"),
    ]
    cur.executemany("INSERT OR REPLACE INTO properties VALUES (?,?,?,?)", properties)

    # ------- carrying amounts (in millions)
    amounts = []
    # Insert some random-ish numbers for 2016-2018 to create distraction
    for year in (2016, 2017, 2018):
        for pid, cat, rtype, _ in properties:
            if pid == 1 and year == 2017:
                # The real value we need – 370 million
                val = 370.0
            elif pid == 1 and year == 2018:
                val = 139.0
            else:
                # Generate some plausible but irrelevant number
                val = round(uniform(50.0, 600.0), 1)
            amounts.append((pid, year, val))
    cur.executemany("INSERT OR REPLACE INTO property_carrying_amounts VALUES (?,?,?)", amounts)

    # ------- ARO components (amounts stored in *thousands*)
    aro_records = []
    # Helper dict with the real beginning balance we need
    real_begin_balances = {2017: 912_926.0, 2018: 946_848.0, 2016: 912_000.0}

    components = [
        "carrying_amount_at_beginning",
        "liabilities_incurred",
        "liabilities_settled",
        "accretion",
        "revisions",
        "foreign_currency_translations",
        "carrying_amount_at_end",
    ]

    for year in (2016, 2017, 2018):
        for comp in components:
            if comp == "carrying_amount_at_beginning":
                amt = real_begin_balances[year]
            else:
                # random noise around tens of thousands
                amt = round(uniform(5_000.0, 120_000.0), 1)
            aro_records.append((year, comp, amt))

    cur.executemany("INSERT OR REPLACE INTO aro_components VALUES (?,?,?)", aro_records)

    conn.commit()


def populate_noise_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Some synthetic commodity prices
    for year in range(2015, 2019):
        for commodity in ("oil", "gas", "ngl"):
            cur.execute(
                "INSERT OR REPLACE INTO commodity_prices VALUES (?,?,?)",
                (year, commodity, round(uniform(15.0, 75.0), 2)),
            )
    # Equity transactions – random noise
    for i in range(1, 11):
        cur.execute(
            "INSERT OR REPLACE INTO equity_transactions VALUES (?,?,?,?)",
            (
                i,
                randint(2014, 2019),
                randint(1_000_000, 10_000_000),
                round(uniform(50.0, 900.0), 1),
            ),
        )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite database that will be created/overwritten"
    )
    args = parser.parse_args()

    # Ensure output directory exists
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)

    # Build DB
    conn = sqlite3.connect(args.output)
    try:
        create_tables(conn)
        populate_core_data(conn)
        populate_noise_tables(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()