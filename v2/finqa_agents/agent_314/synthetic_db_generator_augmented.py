import argparse
import os
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* database generator builds upon the minimal schema that was
sufficient to answer the question.  The goal is to make the environment more
realistic – and therefore harder for an autonomous agent – by

1. Normalising the schema (splitting FX-impact into its own table so it must
   be joined back to *aum_components*),
2. Adding several **irrelevant** asset-types / years, and
3. Creating additional tables that look tempting but are useless for the
   target query.

The correct answer (-3.4 %) is **still reachable** – it only requires fetching
`fx_impact` for (year=2014, asset_type="multi_asset") from *fx_effects* and the
corresponding `ending_aum` from *aum_components*.  All other noise data can be
ignored.
"""

###############################################################################
# Utility helpers
###############################################################################

RANDOM_SEED = 42  # deterministic noise so tests are reproducible
random.seed(RANDOM_SEED)


###############################################################################
# Schema-builder
###############################################################################

def build_db(db_path: str = "synthetic_finance.db") -> None:
    """Create the SQLite DB with a richer (but distractive) schema."""

    # Ensure fresh start ------------------------------------------------------
    if Path(db_path).exists():
        Path(db_path).unlink()  # start from scratch each time

    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Core reference tables
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        /* Master list of asset types */
        CREATE TABLE asset_types (
            asset_type_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name           TEXT UNIQUE NOT NULL
        );

        /* List of calendar years that appear in the dataset (normalisation) */
        CREATE TABLE years (
            year INTEGER PRIMARY KEY
        );

        /* AUM components without FX – FX moved to a separate table */
        CREATE TABLE aum_components (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            year           INTEGER NOT NULL REFERENCES years(year),
            asset_type_id  INTEGER NOT NULL REFERENCES asset_types(asset_type_id),
            starting_aum   REAL    NOT NULL,
            net_inflows    REAL    NOT NULL,
            market_change  REAL    NOT NULL,
            ending_aum     REAL    NOT NULL,
            UNIQUE (year, asset_type_id)
        );

        /* FX-impact extracted into its own table (forces an additional join) */
        CREATE TABLE fx_effects (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            year           INTEGER NOT NULL REFERENCES years(year),
            asset_type_id  INTEGER NOT NULL REFERENCES asset_types(asset_type_id),
            fx_impact      REAL    NOT NULL,
            UNIQUE (year, asset_type_id)
        );

        /* COMPLETELY IRRELEVANT but plausible looking table */
        CREATE TABLE daily_fx_rates (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            date      TEXT NOT NULL,
            currency  TEXT NOT NULL,
            rate      REAL NOT NULL
        );
        """
    )

    # ---------------------------------------------------------------------
    # Populate reference tables
    # ---------------------------------------------------------------------
    asset_types = [
        "multi_asset",
        "equity",
        "fixed_income",
        "alternatives",
        "private_markets",
        "real_assets",
    ]
    cur.executemany(
        "INSERT INTO asset_types(name) VALUES (?) ON CONFLICT(name) DO NOTHING;",
        [(name,) for name in asset_types],
    )

    years = list(range(2010, 2021))  # 2010-2020 inclusive
    cur.executemany("INSERT INTO years(year) VALUES (?) ON CONFLICT(year) DO NOTHING;", [(y,) for y in years])

    # Helper: retrieve asset_type_id quickly
    def atid(name: str) -> int:
        cur.execute("SELECT asset_type_id FROM asset_types WHERE name = ?;", (name,))
        return cur.fetchone()[0]

    # ---------------------------------------------------------------------
    # Insert THE ONLY *relevant* row first (ground-truth figures) ----------
    # ---------------------------------------------------------------------
    multi_id = atid("multi_asset")
    cur.execute(
        """
        INSERT INTO aum_components (year, asset_type_id, starting_aum, net_inflows, market_change, ending_aum)
        VALUES (?,?,?,?,?,?);
        """,
        (2014, multi_id, 341_214, 28_905, 21_044, 377_837),
    )
    cur.execute(
        "INSERT INTO fx_effects (year, asset_type_id, fx_impact) VALUES (?,?,?);",
        (2014, multi_id, -13_326),
    )

    # ---------------------------------------------------------------------
    # Generate **noise** rows for other assets / years ----------------------
    # ---------------------------------------------------------------------

    def random_money(lo: int = 10_000, hi: int = 1_000_000) -> float:
        return float(random.randint(lo, hi))

    for year in years:
        for asset in asset_types:
            if year == 2014 and asset == "multi_asset":
                continue  # already inserted

            aid = atid(asset)
            start = random_money()
            net = random_money(-100_000, 100_000)
            mkt = random_money(-50_000, 150_000)
            fx = random_money(-30_000, 30_000)
            ending = start + net + mkt + fx

            # Insert into core tables ------------------------------------
            cur.execute(
                "INSERT INTO aum_components (year, asset_type_id, starting_aum, net_inflows, market_change, ending_aum) VALUES (?,?,?,?,?,?);",
                (year, aid, start, net, mkt, ending),
            )
            cur.execute(
                "INSERT INTO fx_effects (year, asset_type_id, fx_impact) VALUES (?,?,?);",
                (year, aid, fx),
            )

    # ---------------------------------------------------------------------
    # Populate irrelevant *daily_fx_rates* table with dummy data ----------
    # ---------------------------------------------------------------------
    sample_currencies = ["EUR", "GBP", "JPY", "CNY", "AUD"]
    for day in range(1, 31):  # just January 2015 dummy rates
        dt = f"2015-01-{day:02d}"
        for cur_code in sample_currencies:
            rate_val = round(random.uniform(0.5, 2.0), 4)
            cur.execute(
                "INSERT INTO daily_fx_rates(date, currency, rate) VALUES (?,?,?);",
                (dt, cur_code, rate_val),
            )

    # Finalise --------------------------------------------------------------
    conn.commit()
    conn.close()


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB should be written.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
