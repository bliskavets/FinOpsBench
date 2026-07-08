import argparse
import sqlite3
from random import randint, uniform

"""synthetic_db_generator_augmented.py (FIXED)

This augmented database generator adds decoy data and a richer schema while
preserving the facts required to answer the target question:

    •  2008 NET_SALES for the "home_and_networks_mobility" segment = 10,086
      (millions)
    •  Share of those sales attributable to the TOP-5 customers in 2008 = 42 %

A UNIQUE-constraint failure occurred in the previous version because dummy data
were inserted for the tuple (segment_id, year, top_n) that had already been
populated with the real value.  The helper `_insert_dummy_top_customer_shares`
now skips *both* 2008 **and** 2007 for TOP-5 so duplicates are avoided.  As an
extra safeguard we switched to `INSERT OR IGNORE` when populating the table.
"""

DB_PATH_DEFAULT = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper functions ----------------------------------------------------------
# ---------------------------------------------------------------------------

def _insert_dummy_financial_metrics(cur, segment_id: str, years=range(2005, 2011)):
    """Populate `financial_metrics` with random values for distraction."""
    metric_codes = [
        "NET_SALES",
        "OPERATING_EARNINGS",
        "GROSS_PROFIT",
        "R_AND_D_SPEND",
        "CAPEX",
    ]

    for year in years:
        for metric in metric_codes:
            # Skip real NET_SALES we already inserted for 2008/2007
            if (
                segment_id == "home_and_networks_mobility"
                and metric == "NET_SALES"
                and year in (2008, 2007)
            ):
                continue
            value = randint(1000, 15000)  # millions
            cur.execute(
                "INSERT INTO financial_metrics (segment_id, year, metric_code, value_millions) "
                "VALUES (?, ?, ?, ?);",
                (segment_id, year, metric, value),
            )


def _insert_dummy_top_customer_shares(cur, segment_id: str, years=range(2005, 2011)):
    """Populate `segment_top_customers_share` with random percentages.

    Skips the real rows already present for:
        • (home_and_networks_mobility, 2008, 5)
        • (home_and_networks_mobility, 2007, 5)
    """
    for year in years:
        for top_n in (3, 5, 10):
            # Skip the real rows to avoid UNIQUE-constraint clashes
            if (
                segment_id == "home_and_networks_mobility"
                and top_n == 5
                and year in (2008, 2007)
            ):
                continue
            pct = round(uniform(20.0, 55.0), 1)
            cur.execute(
                "INSERT OR IGNORE INTO segment_top_customers_share (segment_id, year, top_n, share_pct) "
                "VALUES (?, ?, ?, ?);",
                (segment_id, year, top_n, pct),
            )


# ---------------------------------------------------------------------------
# Main builder --------------------------------------------------------------
# ---------------------------------------------------------------------------

def build_augmented_database(db_path: str = DB_PATH_DEFAULT):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1️⃣  Drop old tables (idempotency) -----------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS segments;
        DROP TABLE IF EXISTS financial_metrics;
        DROP TABLE IF EXISTS customer_groups;
        DROP TABLE IF EXISTS segment_customer_group_stats;
        DROP TABLE IF EXISTS segment_top_customers_share;
        """
    )

    # 2️⃣  Create schema ---------------------------------------------------
    cur.execute(
        """
        CREATE TABLE segments (
            segment_id   TEXT PRIMARY KEY,
            display_name TEXT NOT NULL,
            description  TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_metrics (
            segment_id     TEXT NOT NULL,
            year           INTEGER NOT NULL,
            metric_code    TEXT NOT NULL,
            value_millions REAL  NOT NULL,
            PRIMARY KEY (segment_id, year, metric_code),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE customer_groups (
            group_id    TEXT PRIMARY KEY,
            description TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE segment_customer_group_stats (
            segment_id       TEXT NOT NULL,
            year             INTEGER NOT NULL,
            group_id         TEXT NOT NULL,
            customers_count  INTEGER,
            sales_millions   REAL,
            PRIMARY KEY (segment_id, year, group_id),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id),
            FOREIGN KEY (group_id)  REFERENCES customer_groups(group_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE segment_top_customers_share (
            segment_id TEXT NOT NULL,
            year       INTEGER NOT NULL,
            top_n      INTEGER NOT NULL,
            share_pct  REAL    NOT NULL,
            PRIMARY KEY (segment_id, year, top_n),
            FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
        );
        """
    )

    # 3️⃣  Seed lookup tables ---------------------------------------------
    segments = [
        ("home_and_networks_mobility", "Home & Networks Mobility", "Set-top boxes, broadband access, wireless infrastructure"),
        ("mobile_devices", "Mobile Devices", "Handset manufacturing and sales"),
        ("enterprise_solutions", "Enterprise Mobility Solutions", "Two-way radios and enterprise communication equipment"),
        ("other_operations", "Other Operations", "Miscellaneous business units and eliminations"),
    ]
    cur.executemany("INSERT INTO segments VALUES (?, ?, ?);", segments)

    customer_groups = [
        ("TOP_5", "Aggregate of the five largest customers"),
        ("TOP_10", "Aggregate of the ten largest customers"),
        ("DISTRIBUTORS", "Sales via third-party distributors"),
        ("RETAILERS", "Sales via retail chains"),
    ]
    cur.executemany("INSERT INTO customer_groups VALUES (?, ?);", customer_groups)

    # 4️⃣  Insert *real* NET_SALES for the target segment ------------------
    cur.executemany(
        "INSERT INTO financial_metrics VALUES (?, ?, ?, ?);",
        [
            ("home_and_networks_mobility", 2008, "NET_SALES", 10086),
            ("home_and_networks_mobility", 2007, "NET_SALES", 10014),
        ],
    )

    # 4a. Dummy metrics for distraction -----------------------------------
    for seg_id, *_ in segments:
        _insert_dummy_financial_metrics(cur, seg_id)

    # 5️⃣  Insert REAL top-5 share for 2008 & 2007 -------------------------
    cur.executemany(
        "INSERT INTO segment_top_customers_share VALUES (?, ?, ?, ?);",
        [
            ("home_and_networks_mobility", 2008, 5, 42.0),
            ("home_and_networks_mobility", 2007, 5, 42.0),
        ],
    )

    # 5a. Dummy percentages ------------------------------------------------
    for seg_id, *_ in segments:
        _insert_dummy_top_customer_shares(cur, seg_id)

    # 6️⃣  Absolute sales by customer group (decoy) ------------------------
    for seg_id, *_ in segments:
        for year in range(2005, 2011):
            for group_id in ("TOP_5", "TOP_10", "DISTRIBUTORS", "RETAILERS"):
                customers_cnt = randint(1, 120)
                sales_val = randint(200, 9000)
                cur.execute(
                    "INSERT INTO segment_customer_group_stats VALUES (?, ?, ?, ?, ?);",
                    (seg_id, year, group_id, customers_cnt, sales_val),
                )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI wrapper ---------------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (fixed version)")
    parser.add_argument(
        "--output",
        default=DB_PATH_DEFAULT,
        help="Path to the SQLite database file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    build_augmented_database(args.output)


if __name__ == "__main__":
    main()
