import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple


###############################################################################
# Synthetic **AUGMENTED** finance database generator                          #
#                                                                             #
# The original (non-augmented) environment stored only the two year-over-year  #
# net-income deltas that are needed for the task.  In order to make the agent  #
# navigation harder, we now create a richer schema with multiple tables, many  #
# additional metrics, extra years, and quarterly granularity.                  #
#                                                                             #
# ‑ ``annual_financials``  : raw annual figures for several metrics            #
# ‑ ``quarterly_financials`` : quarterly figures that sum up to the annuals    #
# ‑ ``yoy_changes``        : pre-computed year-over-year deltas for *every*    #
#                            metric+year pair present in ``annual_financials`` #
#                                                                             #
# The correct answer is still traceable through the *net income* entries for   #
# 2014→2015 and 2015→2016, but the additional noise and the split across       #
# tables make the trajectory longer and more error-prone for naïve agents.     #
###############################################################################


# ------------------------------ parameters ---------------------------------
NET_INCOME_BASE_2014 = 200.0  # chosen arbitrarily, in millions USD
NET_INCOME_DELTA_14_15 = 13.9
NET_INCOME_DELTA_15_16 = 3.9

# other metrics that will act as distractions
DISTRACTION_METRICS = [
    "operating_revenue",
    "total_assets",
    "cash_and_equivalents",
    "ebitda",
    "capex",
]

YEARS = list(range(2012, 2019))  # 2012-2018 inclusive

# ------------------------- helper generation utils -------------------------

def chunk_into_quarters(annual_total: float) -> List[float]:
    """Randomly split an annual figure into 4 quarterly values that sum up.
    The distribution is kept reasonably even to avoid absurd outliers."""
    # Generate 3 random cut points in (0, 1) then scale
    cuts = sorted([random.random() for _ in range(3)])
    portions = [cuts[0], cuts[1] - cuts[0], cuts[2] - cuts[1], 1 - cuts[2]]
    # minor jitter to avoid equal quarters all the time
    quarters = [round(annual_total * p, 2) for p in portions]
    # adjust last quarter to fix rounding diff
    quarters[-1] = round(annual_total - sum(quarters[:-1]), 2)
    return quarters


def create_tables(cursor: sqlite3.Cursor):
    cursor.executescript(
        """
        DROP TABLE IF EXISTS annual_financials;
        DROP TABLE IF EXISTS quarterly_financials;
        DROP TABLE IF EXISTS yoy_changes;

        CREATE TABLE annual_financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            metric TEXT NOT NULL,
            value_million REAL NOT NULL
        );

        CREATE TABLE quarterly_financials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            metric TEXT NOT NULL,
            value_million REAL NOT NULL,
            UNIQUE(year, quarter, metric)
        );

        CREATE TABLE yoy_changes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric TEXT NOT NULL,
            year_from INTEGER NOT NULL,
            year_to INTEGER NOT NULL,
            change_million REAL NOT NULL,
            UNIQUE(metric, year_from, year_to)
        );
        """
    )


def populate_net_income(cursor: sqlite3.Cursor):
    """Insert the net-income figures so that they match the stated deltas."""
    ni_2014 = NET_INCOME_BASE_2014
    ni_2015 = ni_2014 + NET_INCOME_DELTA_14_15
    ni_2016 = ni_2015 + NET_INCOME_DELTA_15_16

    annual_data = [
        (2014, "net_income", ni_2014),
        (2015, "net_income", ni_2015),
        (2016, "net_income", ni_2016),
    ]

    cursor.executemany(
        "INSERT INTO annual_financials (year, metric, value_million) VALUES (?, ?, ?)",
        annual_data,
    )

    # create the two required yoy rows *plus* unrelated extra rows later
    cursor.executemany(
        "INSERT INTO yoy_changes (metric, year_from, year_to, change_million) VALUES (?, ?, ?, ?)",
        [
            ("net_income", 2014, 2015, NET_INCOME_DELTA_14_15),
            ("net_income", 2015, 2016, NET_INCOME_DELTA_15_16),
        ],
    )

    # quarterly breakdowns for the task-relevant years
    for yr, total in [(2014, ni_2014), (2015, ni_2015), (2016, ni_2016)]:
        quarters = chunk_into_quarters(total)
        cursor.executemany(
            "INSERT INTO quarterly_financials (year, quarter, metric, value_million) VALUES (?, ?, ?, ?)",
            [(yr, q + 1, "net_income", val) for q, val in enumerate(quarters)],
        )


def populate_distraction_metrics(cursor: sqlite3.Cursor):
    """Insert a bunch of additional metrics to clutter the DB."""
    for metric in DISTRACTION_METRICS:
        # assign a random base value in 2012, then random walk
        base_val = random.uniform(50, 500)
        prev_val = base_val
        for yr in YEARS:
            if yr == YEARS[0]:
                val = base_val
            else:
                # random change within ±10%
                delta = prev_val * random.uniform(-0.1, 0.1)
                val = round(prev_val + delta, 2)
            cursor.execute(
                "INSERT INTO annual_financials (year, metric, value_million) VALUES (?, ?, ?)",
                (yr, metric, val),
            )

            # write quarterly splits
            quarters = chunk_into_quarters(val)
            cursor.executemany(
                "INSERT INTO quarterly_financials (year, quarter, metric, value_million) VALUES (?, ?, ?, ?)",
                [(yr, q + 1, metric, qval) for q, qval in enumerate(quarters)],
            )

            # if not first year, store yoy change as well
            if yr > YEARS[0]:
                change = round(val - prev_val, 2)
                cursor.execute(
                    "INSERT INTO yoy_changes (metric, year_from, year_to, change_million) VALUES (?, ?, ?, ?)",
                    (metric, yr - 1, yr, change),
                )
            prev_val = val


def create_augmented_db(db_path: str):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # make PRNG deterministic for reproducibility
    random.seed(42)

    create_tables(cur)
    populate_net_income(cur)
    populate_distraction_metrics(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be stored",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
