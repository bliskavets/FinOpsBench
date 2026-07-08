import argparse
import random
import sqlite3
from typing import List, Tuple


###############################################################################
# Synthetic (augmented) finance DB generator                                  #
#                                                                             #
# Compared with the minimal database created in synthetic_db_generator.py,    #
# the augmented version adds extra tables, years and decoy data in order to   #
# increase the complexity of the environment. The path to the correct answer  #
# (total operating expenses for 2017) still exists but now requires more      #
# focused reasoning:                                                          #
#   * Table `flight_fuel_consumption` supplies the absolute fuel expense.     #
#   * Table `fuel_cost_ratio` supplies how big a share of operating expenses  #
#     that fuel expense represents.                                           #
#   * Numerous irrelevant tables/rows are added to act as distractors.        #
###############################################################################

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _exec_many(cur: sqlite3.Cursor, stmt: str, rows: List[Tuple]):
    """Convenience wrapper around executemany()."""
    if rows:
        cur.executemany(stmt, rows)


# ---------------------------------------------------------------------------
# Data used for the years that are actually relevant (2016–2018). Additional
# fake data for 2014, 2015 and 2019 is generated on the fly to act as noise.
# ---------------------------------------------------------------------------

REAL_YEARS_DATA = {
    2016: {
        "gallons": 4347,
        "avg_price": 1.42,
        "fuel_expense": 6180,
        "fuel_share_pct": 17.6,
    },
    2017: {
        "gallons": 4352,
        "avg_price": 1.73,
        "fuel_expense": 7510,
        "fuel_share_pct": 19.6,
    },
    2018: {
        "gallons": 4447,
        "avg_price": 2.23,
        "fuel_expense": 9896,
        "fuel_share_pct": 23.6,
    },
}

ALL_YEARS = [2014, 2015] + sorted(REAL_YEARS_DATA.keys()) + [2019]


# ---------------------------------------------------------------------------
# Synthetic data generation for noise / distractors
# ---------------------------------------------------------------------------

def _generate_fake_fuel_stats(year: int):
    """Make up somewhat plausible fuel statistics for an arbitrary year."""
    random.seed(year)  # deterministic per year
    gallons = random.randint(3800, 4600)
    avg_price = round(random.uniform(1.4, 2.5), 2)
    fuel_expense = round(gallons * avg_price / 1000, 0) * 1000  # crude approx in millions
    fuel_share_pct = round(random.uniform(15.0, 25.0), 1)
    return gallons, avg_price, fuel_expense, fuel_share_pct


def _compute_total_operating_expenses(fuel_expense_mil: float, fuel_share_pct: float) -> float:
    return fuel_expense_mil / (fuel_share_pct / 100.0)


def _build_operating_components(year: int, total_opex_mil: float, fuel_expense_mil: float):
    """Return a list of (year, component, expense) rows that sum to total_opex."""
    # Split the remaining (non-fuel) portion into arbitrary buckets
    remaining = total_opex_mil - fuel_expense_mil
    if remaining < 0:
        remaining = 0
    # We will generate 4 components beside fuel
    random.seed(year + 42)
    labor = round(remaining * random.uniform(0.28, 0.4))
    maintenance = round(remaining * random.uniform(0.10, 0.2))
    depreciation = round(remaining * random.uniform(0.05, 0.15))
    other = round(remaining - labor - maintenance - depreciation)
    return [
        (year, "Fuel", fuel_expense_mil),
        (year, "Labor", labor),
        (year, "Maintenance", maintenance),
        (year, "Depreciation", depreciation),
        (year, "Other", other),
    ]


def create_augmented_database(db_path: str = DB_DEFAULT_PATH):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # -------------------------------------------------------------------
    # Drop old tables if they exist so re-runs overwrite cleanly
    # -------------------------------------------------------------------
    for tbl in [
        "flight_fuel_consumption",
        "fuel_cost_ratio",
        "operating_expense_components",
        "oil_market",
        "financial_metrics",
    ]:
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")

    # -------------------------------------------------------------------
    # Table definitions
    # -------------------------------------------------------------------

    cur.execute(
        """
        CREATE TABLE flight_fuel_consumption(
            year INTEGER PRIMARY KEY,
            gallons INTEGER,                 -- in millions of gallons
            avg_price_per_gallon REAL,       -- USD
            fuel_expense_mil REAL            -- USD millions
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fuel_cost_ratio(
            year INTEGER PRIMARY KEY,
            fuel_percent_of_opexp REAL       -- percentage like 19.6
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE operating_expense_components(
            year INTEGER,
            component TEXT,
            expense_mil REAL,
            PRIMARY KEY(year, component)
        );
        """
    )

    # Some completely irrelevant (distractor) tables
    cur.execute(
        """
        CREATE TABLE oil_market(
            year INTEGER PRIMARY KEY,
            avg_crude_oil_price REAL         -- USD per barrel
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_metrics(
            year INTEGER,
            metric TEXT,
            value_mil REAL,
            PRIMARY KEY(year, metric)
        );
        """
    )

    # -------------------------------------------------------------------
    # Insert data rows
    # -------------------------------------------------------------------

    flight_rows = []
    ratio_rows = []
    opex_component_rows = []
    oil_market_rows = []
    fin_metric_rows = []

    for yr in ALL_YEARS:
        if yr in REAL_YEARS_DATA:
            data = REAL_YEARS_DATA[yr]
            gallons = data["gallons"]
            avg_price = data["avg_price"]
            fuel_expense = data["fuel_expense"]
            fuel_share_pct = data["fuel_share_pct"]
        else:
            gallons, avg_price, fuel_expense, fuel_share_pct = _generate_fake_fuel_stats(yr)

        # core tables
        flight_rows.append((yr, gallons, avg_price, fuel_expense))
        ratio_rows.append((yr, fuel_share_pct))

        # operating expense components (derived)
        total_opex = _compute_total_operating_expenses(fuel_expense, fuel_share_pct)
        opex_component_rows.extend(_build_operating_components(yr, total_opex, fuel_expense))

        # distractor: world oil price (irrelevant)
        random.seed(yr * 3)
        oil_market_rows.append((yr, round(random.uniform(45, 75), 2)))

        # distractor: various financial metrics (none expose operating expenses directly)
        random.seed(yr * 7)
        fin_metric_rows.extend(
            [
                (yr, "Total_Revenue", round(total_opex * random.uniform(1.1, 1.4))),
                (yr, "Net_Income", round(total_opex * random.uniform(0.05, 0.15))),
            ]
        )

    # bulk insert
    _exec_many(cur, "INSERT INTO flight_fuel_consumption VALUES (?,?,?,?);", flight_rows)
    _exec_many(cur, "INSERT INTO fuel_cost_ratio VALUES (?,?);", ratio_rows)
    _exec_many(cur, "INSERT INTO operating_expense_components VALUES (?,?,?);", opex_component_rows)
    _exec_many(cur, "INSERT INTO oil_market VALUES (?,?);", oil_market_rows)
    _exec_many(cur, "INSERT INTO financial_metrics VALUES (?,?,?);", fin_metric_rows)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Script entry-point (CLI)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for the aircraft-fuel scenario.")
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)
