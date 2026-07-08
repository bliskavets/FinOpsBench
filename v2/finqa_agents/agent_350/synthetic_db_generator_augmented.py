import argparse
import sqlite3
from pathlib import Path


###############################################################################
# Synthetic DB (Augmented) – Foreign-Currency Net Asset Scenario              #
###############################################################################
# In this augmented version we intentionally separate information across      #
# multiple tables so that obtaining the relevant numbers (fair value &        #
# percentage) requires several hops and table joins rather than a single      #
# lookup.                                                                     #
###############################################################################

def create_connection(db_file: str) -> sqlite3.Connection:
    """Create a connection to the SQLite database (or create it if it does not exist)."""
    conn = sqlite3.connect(db_file)
    # Enforce foreign-key constraints
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_tables(conn: sqlite3.Connection):
    """Create the augmented schema."""

    # Table describing each recognised asset entry (one row per asset id)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS assets (
            asset_id       INTEGER PRIMARY KEY,
            year           INTEGER NOT NULL,
            asset_type     TEXT NOT NULL
        );
        """
    )

    # Separate table holding (only) the valuation numbers for each asset
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_valuations (
            asset_id            INTEGER PRIMARY KEY,
            valuation_millions  REAL NOT NULL,
            FOREIGN KEY (asset_id) REFERENCES assets(asset_id) ON DELETE CASCADE
        );
        """
    )

    # Generic key / value store for any numeric metric that can be attached to an asset
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS asset_metrics (
            metric_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id       INTEGER NOT NULL,
            metric_name    TEXT NOT NULL,
            metric_value   REAL NOT NULL,
            FOREIGN KEY (asset_id) REFERENCES assets(asset_id) ON DELETE CASCADE
        );
        """
    )

    conn.commit()


def populate_tables(conn: sqlite3.Connection):
    """Insert synthetic data. Values for 2008 foreign-currency net assets mirror
    the numbers embedded in the scenario so the final answer is retained, but
    the schema is cluttered with unrelated data to increase task difficulty."""

    # ---------------------------------------------------------------------
    # Helper for bulk inserts
    # ---------------------------------------------------------------------
    def many(q, rows):
        conn.executemany(q, rows)

    # ------------------------------------------------------------------
    # 1) Create asset rows (multiple asset types, multiple years)
    # ------------------------------------------------------------------
    assets_rows = [
        # 2008
        (1, 2008, "foreign_currency_net_assets"),   # The *relevant* asset
        (2, 2008, "domestic_currency_net_assets"),
        (3, 2008, "intangible_assets"),
        # 2007 (decoys & historical data)
        (4, 2007, "foreign_currency_net_assets"),
        (5, 2007, "domestic_currency_net_assets"),
        (6, 2007, "intangible_assets"),
        # Additional noise – 2009
        (7, 2009, "foreign_currency_net_assets"),
        (8, 2009, "domestic_currency_net_assets"),
        (9, 2009, "intangible_assets"),
    ]
    many("INSERT OR REPLACE INTO assets(asset_id, year, asset_type) VALUES(?,?,?);", assets_rows)

    # ------------------------------------------------------------------
    # 2) Valuations – only one per asset (FK = asset_id)
    # ------------------------------------------------------------------
    valuations_rows = [
        # 2008
        (1, 1127.0),  # *** critical value ***
        (2, 9800.0),
        (3, 3521.7),
        # 2007
        (4, 1651.0),
        (5, 9100.0),
        (6, 3400.0),
        # 2009 (noise)
        (7, 1180.0),
        (8, 10050.0),
        (9, 3600.2),
    ]
    many("INSERT OR REPLACE INTO asset_valuations(asset_id, valuation_millions) VALUES(?,?);", valuations_rows)

    # ------------------------------------------------------------------
    # 3) Metrics – we only *need* the percentage_of_total for the foreign-currency
    #    asset in 2008, but we add many distracting metrics.
    # ------------------------------------------------------------------
    metrics_rows = [
        # ----------------  2008  ----------------
        # Correct metric the agent ultimately needs
        (1, "percentage_of_total", 7.8),  # *** critical percentage ***

        # Other (distracting) metrics for the same asset
        (1, "value_at_risk", 35.2),
        (1, "risk_weighted_percentage", 3.1),

        # Metrics for unrelated assets (same year)
        (2, "percentage_of_total", 67.7),
        (3, "percentage_of_total", 24.5),

        # ----------------  2007  ----------------
        (4, "percentage_of_total", 9.9),
        (5, "percentage_of_total", 60.5),
        (6, "percentage_of_total", 29.6),

        # ----------------  2009  ---------------- (noise)
        (7, "percentage_of_total", 7.3),
        (8, "percentage_of_total", 70.2),
        (9, "percentage_of_total", 22.5),
    ]
    many("INSERT INTO asset_metrics(asset_id, metric_name, metric_value) VALUES(?,?,?);", metrics_rows)

    conn.commit()


def build_database(db_path: str):
    """Orchestrate DB creation & population."""
    # Ensure directory exists
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    conn = create_connection(db_path)
    try:
        create_tables(conn)
        populate_tables(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB for the foreign-currency net-asset task."
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the SQLite DB will be created"
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
