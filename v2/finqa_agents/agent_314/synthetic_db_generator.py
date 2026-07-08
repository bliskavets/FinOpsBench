import argparse
import sqlite3
import os

"""
This script builds a tiny **SQLite** database that holds exactly the data
required to compute the answer to the question:

    "what percent change did the fx impact have on the 2014 multi-asset value?"

It creates one table – `aum_components` – with a **UNIQUE** constraint on the
combination of `(year, asset_type)` so that we can use SQLite's `ON CONFLICT …
DO UPDATE` upsert syntax safely.  (The previous version raised
`sqlite3.OperationalError: ON CONFLICT clause does not match any PRIMARY KEY or
UNIQUE constraint` because the referenced columns were not unique.)
"""

# ---------------------------------------------------------------------------
# DB-builder helper
# ---------------------------------------------------------------------------

def build_db(db_path: str) -> None:
    """Create (or update) the SQLite database at *db_path*."""

    # Ensure parent directory exists ------------------------------------------------
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1️⃣  Create schema (with UNIQUE constraint)                          
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS aum_components (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            year            INTEGER NOT NULL,
            asset_type      TEXT    NOT NULL,
            starting_aum    REAL    NOT NULL,   -- 12-31 prior-year AUM (millions)
            net_inflows     REAL    NOT NULL,   -- Net inflows/outflows (millions)
            market_change   REAL    NOT NULL,   -- Market appreciation (millions)
            fx_impact       REAL    NOT NULL,   -- FX-rate impact (millions)
            ending_aum      REAL    NOT NULL,   -- 12-31 current-year AUM (millions)
            UNIQUE (year, asset_type)           -- <-- needed for UPSERT
        );
        """
    )

    # ---------------------------------------------------------------------
    # 2️⃣  Insert / upsert data row                                        
    # ---------------------------------------------------------------------
    data_row = {
        "year": 2014,
        "asset_type": "multi_asset",
        "starting_aum": 341_214,
        "net_inflows": 28_905,
        "market_change": 21_044,
        "fx_impact": -13_326,
        "ending_aum": 377_837,
    }

    cur.execute(
        """
        INSERT INTO aum_components (
            year, asset_type, starting_aum, net_inflows, market_change, fx_impact, ending_aum
        ) VALUES (
            :year, :asset_type, :starting_aum, :net_inflows, :market_change, :fx_impact, :ending_aum
        )
        ON CONFLICT(year, asset_type) DO UPDATE SET
            starting_aum  = excluded.starting_aum,
            net_inflows   = excluded.net_inflows,
            market_change = excluded.market_change,
            fx_impact     = excluded.fx_impact,
            ending_aum    = excluded.ending_aum;
        """,
        data_row,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Create the synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    build_db(args.output)


if __name__ == "__main__":
    main()
