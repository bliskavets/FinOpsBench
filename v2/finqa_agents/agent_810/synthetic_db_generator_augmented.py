import argparse
import os
import sqlite3
import random

###############################################################################
# synthetic_db_generator_augmented.py                                         #
###############################################################################
# A more elaborate version of the synthetic database used in earlier steps.  #
#                                                                            #
# Goals of the augmented database:                                            #
#   1. Preserve all information required to answer the original question.     #
#   2. Introduce additional structure (two-hop indirection) and noise tables  #
#      so that an agent has to reason a bit more to arrive at the answer.     #
#                                                                            #
# Schema (key tables):                                                        #
#   amortization_summary (summary_id INTEGER PK, category TEXT)               #
#       – only two rows: historical vs future amortisations                   #
#                                                                            #
#   amortization_yearly (row_id INTEGER PK,                                  #
#                       summary_id INTEGER FK → amortization_summary,        #
#                       fiscal_year INTEGER,                                 #
#                       amount_millions INTEGER)                             #
#       – contains *all* yearly amounts, both past and future.                #
#                                                                            #
#   plant_assets, liabilities, random_metrics – distractor tables.            #
###############################################################################

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Primary tables necessary for the task (but with extra indirection)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS amortization_summary(
            summary_id     INTEGER PRIMARY KEY,
            category       TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS amortization_yearly(
            row_id         INTEGER PRIMARY KEY,
            summary_id     INTEGER NOT NULL,
            fiscal_year    INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            FOREIGN KEY(summary_id) REFERENCES amortization_summary(summary_id)
        );
        """
    )

    # Several irrelevant / noise tables
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plant_assets(
            plant_id    INTEGER PRIMARY KEY,
            plant_name  TEXT,
            asset_value_mil INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS liabilities(
            liability_id  INTEGER PRIMARY KEY,
            liability_type TEXT,
            amount_millions INTEGER
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS random_metrics(
            metric_id INTEGER PRIMARY KEY,
            metric_name TEXT,
            metric_value REAL
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection, seed: int = 0):
    random.seed(seed)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1. amortization_summary – two logical buckets                         
    # ---------------------------------------------------------------------
    summary_rows = [
        (1, "Historical amortization to revenue"),  # contains 2007-2009 (needed)
        (2, "Future amortization schedule"),        # contains 2010-2014 (noise for Q)
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO amortization_summary(summary_id, category) VALUES (?, ?);",
        summary_rows,
    )

    # ---------------------------------------------------------------------
    # 2. amortization_yearly – both relevant and irrelevant rows            
    # ---------------------------------------------------------------------
    # Required historical data
    historical_rows = [
        (1, 1, 2007, 50),
        (2, 1, 2008, 76),
        (3, 1, 2009, 53),
    ]
    
    # Optional extra historical noise
    extra_hist_years = [(yr, random.randint(20, 80)) for yr in range(2000, 2007)]
    extra_hist_rows = [
        (row_id + 100, 1, yr, amt) for row_id, (yr, amt) in enumerate(extra_hist_years, start=1)
    ]

    # Future schedule (noise relative to the Q but may be used for tricks later)
    future_rows_raw = [
        (2010, 46),
        (2011, 43),
        (2012, 17),
        (2013, 18),
        (2014, 16),
    ]
    future_rows = [
        (row_id + 200, 2, yr, amt) for row_id, (yr, amt) in enumerate(future_rows_raw, start=1)
    ]

    all_amort_rows = historical_rows + extra_hist_rows + future_rows
    cur.executemany(
        "INSERT OR REPLACE INTO amortization_yearly(row_id, summary_id, fiscal_year, amount_millions) VALUES (?, ?, ?, ?);",
        all_amort_rows,
    )

    # ---------------------------------------------------------------------
    # 3. Populate distraction tables                                        
    # ---------------------------------------------------------------------
    plants = [
        (1, "Indian Point 3", 727),
        (2, "FitzPatrick", 680),
        (3, "Palisades", 500),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO plant_assets(plant_id, plant_name, asset_value_mil) VALUES (?, ?, ?);",
        plants,
    )

    liabilities = [
        (1, "Decommissioning", 220),
        (2, "PPA below-market", 420),
        (3, "Other", 44),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO liabilities(liability_id, liability_type, amount_millions) VALUES (?, ?, ?);",
        liabilities,
    )

    metrics = [
        (1, "ROA", 3.2),
        (2, "Debt/Equity", 1.1),
        (3, "Quick Ratio", 0.8),
    ]
    cur.executemany(
        "INSERT OR REPLACE INTO random_metrics(metric_id, metric_name, metric_value) VALUES (?, ?, ?);",
        metrics,
    )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be written.",
    )
    args = parser.parse_args()

    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    # Create & populate database
    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
        print(f"Augmented synthetic database created at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
