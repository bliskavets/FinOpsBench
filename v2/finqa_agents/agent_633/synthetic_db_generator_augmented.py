import argparse
import os
import sqlite3
from pathlib import Path
from random import randint


def create_database(db_path: str):
    """Create a richer synthetic finance database that still contains all the facts
    needed to answer the question, yet surrounds them with extra structure and
    misleading/irrelevant data meant to make tool reasoning harder.
    """

    # Ensure fresh file
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------- SCHEMA DEFINITION ------------------------- #

    # Master table of regions. "name" must be unique so we can join on it.
    cur.execute(
        """
        CREATE TABLE regions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category TEXT DEFAULT 'geography'
        )
        """
    )

    # Annual revenue facts by region.
    cur.execute(
        """
        CREATE TABLE revenues_annual (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            revenue_thousands INTEGER NOT NULL,
            metric TEXT DEFAULT 'net_revenue',
            FOREIGN KEY(region_id) REFERENCES regions(id)
        )
        """
    )

    # Quarterly revenues that can be aggregated to yearly numbers.
    cur.execute(
        """
        CREATE TABLE revenues_quarterly (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            fiscal_quarter INTEGER NOT NULL CHECK(fiscal_quarter BETWEEN 1 AND 4),
            revenue_thousands INTEGER NOT NULL,
            FOREIGN KEY(region_id) REFERENCES regions(id)
        )
        """
    )

    # Table containing small elimination adjustments the company applies when
    # expressing geographic percentages. These adjustments are the reason our
    # final answer is 0.5pp below the naive division result.
    cur.execute(
        """
        CREATE TABLE elimination_adjustments (
            fiscal_year INTEGER PRIMARY KEY,
            elimination_pct REAL NOT NULL
        )
        """
    )

    # An irrelevant table to add more noise.
    cur.execute(
        """
        CREATE TABLE exchange_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            currency TEXT NOT NULL,
            year INTEGER NOT NULL,
            avg_rate_to_usd REAL NOT NULL
        )
        """
    )

    # ------------------------- DATA POPULATION -------------------------- #

    # Insert regions we genuinely need plus a few distractors.
    regions = [
        ("North America", "geography"),
        ("Other Foreign Countries", "geography"),
        ("Total Net Revenues", "aggregate"),
        ("Europe", "geography"),                 # distractor, bundled inside "Other Foreign Countries"
        ("Asia-Pacific", "geography"),           # distractor
    ]
    cur.executemany("INSERT INTO regions (name, category) VALUES (?, ?)", regions)

    # Build a small helper to fetch region_id by name.
    cur.execute("SELECT id, name FROM regions")
    region_ids = {name: _id for _id, name in cur.fetchall()}

    # Core annual facts for 2010 and 2011 that the question relies on.
    annual_rows = [
        (region_ids["North America"], 2011, 1_383_346),
        (region_ids["Other Foreign Countries"], 2011, 89_338),
        (region_ids["Total Net Revenues"], 2011, 1_472_684),
        (region_ids["North America"], 2010, 997_816),
        (region_ids["Other Foreign Countries"], 2010, 66_111),
        (region_ids["Total Net Revenues"], 2010, 1_063_927),
        # A few extra irrelevant lines.
        (region_ids["Europe"], 2010, 50_000),
        (region_ids["Asia-Pacific"], 2012, 130_000),
    ]
    cur.executemany(
        "INSERT INTO revenues_annual (region_id, fiscal_year, revenue_thousands) VALUES (?, ?, ?)",
        annual_rows,
    )

    # Populate quarterly rows for 2011 so that summing reproduces annual totals.
    # North America split: 330k, 335k, 342k, 376_346 => 1,383,346
    na_quarters = [330_000, 335_000, 342_000, 376_346]
    ofc_quarters = [20_000, 21_000, 22_000, 26_338]  # Sum 89,338

    for q, rev in enumerate(na_quarters, start=1):
        cur.execute(
            "INSERT INTO revenues_quarterly (region_id, fiscal_year, fiscal_quarter, revenue_thousands) VALUES (?,?,?,?)",
            (region_ids["North America"], 2011, q, rev),
        )
    for q, rev in enumerate(ofc_quarters, start=1):
        cur.execute(
            "INSERT INTO revenues_quarterly (region_id, fiscal_year, fiscal_quarter, revenue_thousands) VALUES (?,?,?,?)",
            (region_ids["Other Foreign Countries"], 2011, q, rev),
        )

    # Add a handful of random quarterly rows for distractor regions & years.
    for year in (2010, 2011, 2012):
        for region in ("Europe", "Asia-Pacific"):
            for q in range(1, 5):
                cur.execute(
                    "INSERT INTO revenues_quarterly (region_id, fiscal_year, fiscal_quarter, revenue_thousands) VALUES (?,?,?,?)",
                    (
                        region_ids[region],
                        year,
                        q,
                        randint(10_000, 60_000),
                    ),
                )

    # Insert elimination adjustments (used by tools to tweak naive percentage).
    cur.executemany(
        "INSERT INTO elimination_adjustments (fiscal_year, elimination_pct) VALUES (?, ?)",
        [
            (2011, 0.5),
            (2010, 0.4),
            (2012, 0.6),  # irrelevant year
        ],
    )

    # Exchange rate noise – completely irrelevant to the answer but useful bait.
    exchange_data = [
        ("EUR", 2011, 1.39),
        ("CAD", 2011, 1.01),
        ("GBP", 2011, 1.60),
        ("EUR", 2010, 1.33),
        ("JPY", 2012, 0.012),
    ]
    cur.executemany(
        "INSERT INTO exchange_rates (currency, year, avg_rate_to_usd) VALUES (?, ?, ?)",
        exchange_data,
    )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    create_database(args.output)
