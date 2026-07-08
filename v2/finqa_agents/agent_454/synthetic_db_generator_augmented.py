import argparse
import sqlite3
from pathlib import Path

###############################################################################
# Synthetic data specification                                                #
###############################################################################

# Years we care about (copied from original scenario)
YEARS = [2009, 2010, 2011, 2012, 2013]

# Global weighted-average supply of berths marketed worldwide.
GLOBAL_BERTHS = {
    2009: 363_000,
    2010: 391_000,
    2011: 412_000,
    2012: 425_000,
    2013: 432_000,
}

# Company registry (id, name)
COMPANIES = [
    (1, "Royal Caribbean Cruises Ltd."),
    (2, "Carnival Corporation & plc"),
    (3, "Norwegian Cruise Line"),
    (4, "MSC Cruises"),
]

# Royal Caribbean berth counts come directly from the scenario’s table.
RCCL_BERTHS = {
    2009: 84_050,
    2010: 92_300,
    2011: 92_650,
    2012: 98_650,
    2013: 98_750,
}

# Synthetic berth numbers for *other* companies (pure distractors).
OTHER_COMPANY_BERTHS = {
    2: {  # Carnival
        2009: 135_000,
        2010: 140_000,
        2011: 145_000,
        2012: 147_000,
        2013: 150_000,
    },
    3: {  # Norwegian
        2009: 30_000,
        2010: 32_000,
        2011: 35_000,
        2012: 38_000,
        2013: 40_000,
    },
    4: {  # MSC
        2009: 25_000,
        2010: 28_000,
        2011: 30_000,
        2012: 33_000,
        2013: 35_000,
    },
}

# Region registry (id, name)
REGIONS = [
    (1, "North America"),
    (2, "Europe"),
    (3, "Asia/Pacific"),
    (4, "Other"),
]

# Region split ratios – deliberately *approximate* to create minor rounding
# discrepancies so agents need to reason about the remainder.
REGION_RATIOS = {
    1: 0.55,   # North America
    2: 0.30,   # Europe
    3: 0.05,   # Asia/Pacific
    4: 0.10,   # Other (remainder will be adjusted to keep totals exact)
}

###############################################################################
# Database builder                                                            #
###############################################################################

def build_database(db_path: str):
    """Create a richer SQLite database that stores berth statistics split across
    multiple tables (companies, regions, yearly observations).  The design
    intentionally requires *joins* or *aggregation* to retrieve global totals,
    thereby lengthening the reasoning path an autonomous agent must take.
    """

    db_file = Path(db_path)
    if db_file.exists():
        db_file.unlink()  # recreate from scratch to stay deterministic

    conn = sqlite3.connect(str(db_file))
    cur = conn.cursor()

    # 1. Dimension tables -----------------------------------------------------
    cur.execute(
        """CREATE TABLE companies (
                company_id INTEGER PRIMARY KEY,
                name       TEXT NOT NULL UNIQUE
            );"""
    )

    cur.execute(
        """CREATE TABLE regions (
                region_id INTEGER PRIMARY KEY,
                name      TEXT NOT NULL UNIQUE
            );"""
    )

    # 2. Fact tables ----------------------------------------------------------
    cur.execute(
        """CREATE TABLE company_berths (
                company_id INTEGER NOT NULL,
                year       INTEGER NOT NULL,
                berths     INTEGER NOT NULL,
                PRIMARY KEY (company_id, year),
                FOREIGN KEY (company_id) REFERENCES companies(company_id)
            );"""
    )

    cur.execute(
        """CREATE TABLE region_berths (
                region_id INTEGER NOT NULL,
                year      INTEGER NOT NULL,
                berths    INTEGER NOT NULL,
                PRIMARY KEY (region_id, year),
                FOREIGN KEY (region_id) REFERENCES regions(region_id)
            );"""
    )

    # ------------------------------------------------------------------------
    # Populate dimension tables
    cur.executemany("INSERT INTO companies(company_id, name) VALUES (?, ?);", COMPANIES)
    cur.executemany("INSERT INTO regions(region_id, name)   VALUES (?, ?);", REGIONS)

    # Populate company_berths -------------------------------------------------
    # Royal Caribbean first (company_id = 1)
    company_rows = [
        (1, yr, RCCL_BERTHS[yr]) for yr in YEARS
    ]

    # Other companies (distractor data)
    for comp_id, yearly in OTHER_COMPANY_BERTHS.items():
        company_rows.extend((comp_id, yr, yearly[yr]) for yr in YEARS)

    cur.executemany(
        "INSERT INTO company_berths(company_id, year, berths) VALUES (?, ?, ?);",
        company_rows,
    )

    # Populate region_berths --------------------------------------------------
    region_rows = []
    for yr in YEARS:
        global_total = GLOBAL_BERTHS[yr]
        remainder = global_total  # will subtract as we add rows
        for region_id, ratio in REGION_RATIOS.items():
            if region_id == 4:
                # Use whatever is left to guarantee exact global total
                berths = remainder
            else:
                berths = int(global_total * ratio)
                remainder -= berths
            region_rows.append((region_id, yr, berths))

    cur.executemany(
        "INSERT INTO region_berths(region_id, year, berths) VALUES (?, ?, ?);",
        region_rows,
    )

    conn.commit()
    conn.close()

###############################################################################
# Entry-point                                                                 #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic cruise-industry database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the output SQLite database",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
