import argparse
import os
import sqlite3
from itertools import count


# ---------------------------------------------------------------------------
# Synthetic (augmented) finance DB generator
# ---------------------------------------------------------------------------
# The goal of this generator is to create a significantly more complex schema
# than the one used in the minimal environment so that an agent must navigate
# through multiple tables (and potentially misleading information) to obtain
# the correct weighted-average fair values for stock-option grants.
# ---------------------------------------------------------------------------


def create_option_grants(cur):
    """Populate the option_grants table with realistic but synthetic data.

    We carefully craft the STOCK_OPTION rows for 2014-2016 so that their
    weighted-average fair values equal 9.15, 10.67 and 9.35 respectively.
    Additional rows (other grant types / other years) are inserted as noise.
    """

    cur.execute(
        """
        CREATE TABLE option_grants (
            grant_id      INTEGER PRIMARY KEY,
            grant_year    INTEGER NOT NULL,
            grant_type    TEXT    NOT NULL,   -- e.g. STOCK_OPTION, RSU, ESPP
            fair_value    REAL    NOT NULL,   -- fair-value per unit
            quantity      INTEGER NOT NULL    -- number of units granted
        );
        """
    )

    gid = count(start=1)

    # Helper to insert
    def add(year, gtype, fv, qty):
        cur.execute(
            "INSERT INTO option_grants (grant_id, grant_year, grant_type, fair_value, quantity) VALUES (?, ?, ?, ?, ?);",
            (next(gid), year, gtype, fv, qty),
        )

    # ---- Core STOCK_OPTION grants (values engineered to hit target averages) ----
    # 2014 target avg = 9.15  (use two grants: 9.00 & 9.30, equal quantities)
    add(2014, "STOCK_OPTION", 9.00, 500_000)
    add(2014, "STOCK_OPTION", 9.30, 500_000)  # weighted avg (9+9.3)/2 = 9.15

    # 2015 target avg = 10.67 (three grants with varied quantities)
    #   400k @ 10.00, 300k @ 11.50, 300k @ 10.60  → weighted avg 10.67
    add(2015, "STOCK_OPTION", 10.00, 400_000)
    add(2015, "STOCK_OPTION", 11.50, 300_000)
    add(2015, "STOCK_OPTION", 10.60, 300_000)

    # 2016 target avg = 9.35 (two grants: 9.00 & 9.70, equal quantities)
    add(2016, "STOCK_OPTION", 9.00, 500_000)
    add(2016, "STOCK_OPTION", 9.70, 500_000)

    # ---- Distractor STOCK_OPTION grants for other years (not used in answer) ----
    add(2017, "STOCK_OPTION", 9.80, 600_000)
    add(2018, "STOCK_OPTION", 10.10, 550_000)

    # ---- Irrelevant grant types (RSU, ESPP) across all years ----
    import random
    random.seed(42)
    for yr in range(2014, 2019):
        for _ in range(3):
            gtype = random.choice(["RSU", "ESPP", "PERFORMANCE_UNIT"])
            fv = round(random.uniform(20.0, 80.0), 2)
            qty = random.randint(10_000, 150_000)
            add(yr, gtype, fv, qty)


def create_annual_summaries(cur):
    """Pre-computed weighted-average fair values by year (convenience table)."""

    cur.execute(
        """
        CREATE TABLE option_fair_value_summary (
            year INTEGER PRIMARY KEY,
            weighted_avg_fair_value REAL NOT NULL
        );
        """
    )

    summary_rows = [
        (2014, 9.15),
        (2015, 10.67),
        (2016, 9.35),
        (2017, 9.80),
        (2018, 10.10),
    ]
    cur.executemany(
        "INSERT INTO option_fair_value_summary (year, weighted_avg_fair_value) VALUES (?, ?);",
        summary_rows,
    )


def create_misc_financial_metrics(cur):
    """Create an additional table with noisy but plausible financial metrics."""
    cur.execute(
        """
        CREATE TABLE annual_metrics (
            year INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            metric_value REAL,
            PRIMARY KEY (year, metric_name)
        );
        """
    )

    metrics = [
        (2016, "risk_free_rate", 1.2),
        (2016, "volatility", 20.4),
        (2016, "dividend_yield", 1.6),
        (2015, "risk_free_rate", 1.4),
        (2015, "volatility", 21.7),
        (2015, "dividend_yield", 1.6),
        (2014, "risk_free_rate", 1.4),
        (2014, "volatility", 21.2),
        (2014, "dividend_yield", 1.6),
    ]
    cur.executemany(
        "INSERT INTO annual_metrics (year, metric_name, metric_value) VALUES (?, ?, ?);",
        metrics,
    )


def create_db(path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)

    # Remove old DB if present so the script is idempotent
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Build individual parts
    create_option_grants(cur)
    create_annual_summaries(cur)
    create_misc_financial_metrics(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
