import argparse
import sqlite3
from pathlib import Path
import random


###########################################################################
# Synthetic DB (augmented version) generator
###########################################################################
# The original minimal database stored the weighted-average estimated fair
# value directly in a single table.  In order to make the retrieval path
# longer and add a few potential "traps" for an agent, we now split the
# information across multiple tables and add irrelevant rows.
#
# Schema overview
# ---------------
# 1. stock_option_grants
#      grant_id   INTEGER  PK
#      year       INTEGER  (e.g. 2011)
#      award_type TEXT     ("employee", "director", etc.)
#
# 2. stock_option_valuations
#      valuation_id    INTEGER PK
#      grant_id        INTEGER  FK → stock_option_grants(grant_id)
#      valuation_metric TEXT    (e.g. "weighted_avg_estimated_fair_value",
#                                 "intrinsic_value", "market_price")
#      value            REAL
#
# 3. yearly_volatility_assumptions   — completely irrelevant to the target
#                                     question but useful for distraction.
#      id          INTEGER PK
#      year        INTEGER
#      metric      TEXT      ("expected_volatility", etc.)
#      value       REAL
#
# The answer is still reachable:
#   (a) locate the grant(s) for a given year in stock_option_grants;
#   (b) join to stock_option_valuations where valuation_metric =
#       "weighted_avg_estimated_fair_value" to obtain the number; finally
#   (c) compute the percentage decline between 2011 and 2012.
###########################################################################

def create_augmented_db(db_path: str):
    """Create a more intricate SQLite database for the synthetic environment."""

    # Ensure the directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Drop old tables if they exist so the script is idempotent
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS yearly_volatility_assumptions;
        DROP TABLE IF EXISTS stock_option_valuations;
        DROP TABLE IF EXISTS stock_option_grants;
        """
    )

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE stock_option_grants (
            grant_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            year        INTEGER NOT NULL,
            award_type  TEXT NOT NULL
        );

        CREATE TABLE stock_option_valuations (
            valuation_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            grant_id         INTEGER NOT NULL,
            valuation_metric TEXT NOT NULL,
            value            REAL NOT NULL,
            FOREIGN KEY (grant_id) REFERENCES stock_option_grants(grant_id)
        );

        CREATE TABLE yearly_volatility_assumptions (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year    INTEGER NOT NULL,
            metric  TEXT NOT NULL,
            value   REAL NOT NULL
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert the *true* data required for the target question.
    # ------------------------------------------------------------------
    true_values_by_year = {
        2010: 5.28,
        2011: 5.35,
        2012: 4.77,
    }

    grants_for_year = {}
    for yr in true_values_by_year:
        cur.execute(
            "INSERT INTO stock_option_grants (year, award_type) VALUES (?, ?);",
            (yr, "employee"),
        )
        grants_for_year[yr] = cur.lastrowid  # capture the generated grant_id

    # Insert the corresponding valuation rows (correct metric)
    for yr, grant_id in grants_for_year.items():
        cur.execute(
            """
            INSERT INTO stock_option_valuations
            (grant_id, valuation_metric, value)
            VALUES (?, 'weighted_avg_estimated_fair_value', ?);
            """,
            (grant_id, true_values_by_year[yr]),
        )

    # ------------------------------------------------------------------
    # Add distracting / irrelevant rows to increase complexity.
    # ------------------------------------------------------------------
    random.seed(42)
    extra_years = [2008, 2009, 2013, 2014, 2015]

    # Add extra grants and valuations with misleading metrics / values
    for yr in extra_years:
        num_grants = random.randint(1, 3)
        for _ in range(num_grants):
            cur.execute(
                "INSERT INTO stock_option_grants (year, award_type) VALUES (?, ?);",
                (yr, random.choice(["employee", "director", "consultant"])),
            )
            g_id = cur.lastrowid

            # Insert a mix of valuation metrics, none of which are the target one
            for metric in ["intrinsic_value", "market_price"]:
                fake_val = round(random.uniform(1.0, 15.0), 2)
                cur.execute(
                    """
                    INSERT INTO stock_option_valuations
                    (grant_id, valuation_metric, value) VALUES (?, ?, ?);
                    """,
                    (g_id, metric, fake_val),
                )

    # Populate volatility assumption table (completely irrelevant to the answer)
    vol_metrics = [
        ("expected_volatility", 27.8),
        ("risk_free_rate", 0.8),
        ("dividend_yield", 3.2),
        ("expected_life", 4.5),
    ]
    for yr in list(true_values_by_year.keys()) + extra_years:
        for metric, base_val in vol_metrics:
            noise = random.uniform(-2.0, 2.0)
            cur.execute(
                "INSERT INTO yearly_volatility_assumptions (year, metric, value) VALUES (?, ?, ?);",
                (yr, metric, round(base_val + noise, 2)),
            )

    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be saved (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
