import argparse
import os
import sqlite3
from random import uniform, randint, choice, random

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a beefed-up version of the synthetic finance database that is purposely
more convoluted than the minimal version produced earlier.  The goal is to keep
all information necessary to compute the 2004 share of the net-revenue change
caused by the "volume/weather" driver – yet scatter the relevant figures
through several inter-related tables and surround them with distracting but
plausible looking data.

Schema overview
===============
1. fiscal_years                – one row per year with a surrogate key.
2. net_revenue_summary         – total company net revenue, FK to fiscal_years.
3. driver_catalog              – unique list of all change-drivers (with a label
                                 and a broader category to mislead the agent).
4. driver_impacts              – numeric YoY impact *before* any ex-post
                                 adjustments (FK to both fiscal_years &
                                 driver_catalog).
5. driver_adjustments          – optional +/- tweaks applied to a driver in a
                                 given year (reg-asset amortisations, true-ups,
                                 re-class, etc.).  For the 2004 volume/weather
                                 driver no adjustment is recorded (so the final
                                 impact equals the base impact).
6. operating_segments          – dummy table listing business segments.
7. segment_net_revenue         – decoy table with segment revenues – **not**
                                 needed for the task but adds noise.

The agent, if naively tempted to aggregate segment_net_revenue, will not obtain
what is actually needed.  The correct approach is to:
  – fetch total YoY change from net_revenue_summary (JOIN with fiscal_years)
  – fetch driver_impacts for year 2004 & driver "volume_weather", then add any
    driver_adjustments (zero in this case).

Data notes
==========
• Besides 2003 and 2004, we also insert extra years (2001-2007) with random
  values so that simple LIMIT 1 queries are unreliable.
• For every year we also insert a handful of irrelevant drivers (fuel_price,
  O&M_efficiency, hedging_gain, misc) with random impacts.
"""

def build_db(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Drop existing tables for idempotency
    tables = [
        "segment_net_revenue",
        "operating_segments",
        "driver_adjustments",
        "driver_impacts",
        "driver_catalog",
        "net_revenue_summary",
        "fiscal_years",
    ]
    for t in tables:
        cur.execute(f"DROP TABLE IF EXISTS {t};")

    # 1. fiscal_years
    cur.execute(
        """
        CREATE TABLE fiscal_years (
            fy_id       INTEGER PRIMARY KEY,  -- surrogate key
            year        INTEGER UNIQUE
        );
        """
    )

    # 2. net_revenue_summary
    cur.execute(
        """
        CREATE TABLE net_revenue_summary (
            fy_id       INTEGER PRIMARY KEY,         -- FK to fiscal_years
            net_revenue REAL,
            FOREIGN KEY (fy_id) REFERENCES fiscal_years(fy_id)
        );
        """
    )

    # 3. driver_catalog
    cur.execute(
        """
        CREATE TABLE driver_catalog (
            driver_id   INTEGER PRIMARY KEY,
            driver_name TEXT UNIQUE,
            category    TEXT
        );
        """
    )

    # 4. driver_impacts  (base impact before adjustments)
    cur.execute(
        """
        CREATE TABLE driver_impacts (
            fy_id       INTEGER,
            driver_id   INTEGER,
            base_amount REAL,          -- in millions
            PRIMARY KEY (fy_id, driver_id),
            FOREIGN KEY (fy_id)     REFERENCES fiscal_years(fy_id),
            FOREIGN KEY (driver_id) REFERENCES driver_catalog(driver_id)
        );
        """
    )

    # 5. driver_adjustments (+/-)
    cur.execute(
        """
        CREATE TABLE driver_adjustments (
            fy_id         INTEGER,
            driver_id     INTEGER,
            adj_amount    REAL,
            reason        TEXT,
            FOREIGN KEY (fy_id)     REFERENCES fiscal_years(fy_id),
            FOREIGN KEY (driver_id) REFERENCES driver_catalog(driver_id)
        );
        """
    )

    # 6. operating_segments (noise)
    cur.execute(
        """
        CREATE TABLE operating_segments (
            segment_id INTEGER PRIMARY KEY,
            segment_name TEXT UNIQUE
        );
        """
    )

    # 7. segment_net_revenue (noise)
    cur.execute(
        """
        CREATE TABLE segment_net_revenue (
            segment_id   INTEGER,
            fy_id        INTEGER,
            net_revenue  REAL,
            FOREIGN KEY (segment_id) REFERENCES operating_segments(segment_id),
            FOREIGN KEY (fy_id)      REFERENCES fiscal_years(fy_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate reference tables
    # ------------------------------------------------------------------
    # Years 2001-2007 (inclusive)
    years = list(range(2001, 2008))
    cur.executemany("INSERT INTO fiscal_years(year) VALUES (?);", [(y,) for y in years])

    # Map year -> fy_id for convenience
    cur.execute("SELECT fy_id, year FROM fiscal_years;")
    fy_map = {row[1]: row[0] for row in cur.fetchall()}

    # Insert driver_catalog
    drivers = [
        ("base_rates", "pricing"),
        ("volume_weather", "volume"),
        ("deferrals_2004", "accounting"),
        ("price_unbilled", "pricing"),
        ("other", "misc"),
        # Irrelevant drivers
        ("fuel_price", "commodity"),
        ("O&M_efficiency", "cost"),
        ("hedging_gain", "financial"),
        ("misc", "misc"),
    ]
    cur.executemany("INSERT INTO driver_catalog(driver_name, category) VALUES(?, ?);", drivers)

    # Map driver_name -> driver_id
    cur.execute("SELECT driver_id, driver_name FROM driver_catalog;")
    dmap = {row[1]: row[0] for row in cur.fetchall()}

    # Insert net_revenue_summary for each year (values in millions) – only 2003 & 2004 are
    # true; others are random noise.
    true_values = {
        2003: 208.3,
        2004: 239.0,
    }
    for y in years:
        if y in true_values:
            val = true_values[y]
        else:
            # random plausible numbers between 150 and 300
            val = round(uniform(150, 300), 1)
        cur.execute(
            "INSERT INTO net_revenue_summary(fy_id, net_revenue) VALUES(?, ?);",
            (fy_map[y], val),
        )

    # Helper: random impact generator for irrelevant drivers
    def rnd_imp():
        return round(uniform(-15, 15), 2)

    # Insert driver impacts for each year
    for y in years:
        fy_id = fy_map[y]
        # Always include irrelevant drivers with random impacts
        for dn in ["fuel_price", "O&M_efficiency", "hedging_gain", "misc"]:
            cur.execute(
                "INSERT INTO driver_impacts(fy_id, driver_id, base_amount) VALUES(?, ?, ?);",
                (fy_id, dmap[dn], rnd_imp()),
            )

        # Special handling for 2004 (the year of interest)
        if y == 2004:
            # true impacts (from scenario) – these will reconcile exactly.
            driver_values_2004 = {
                "base_rates": 10.6,
                "volume_weather": 8.3,
                "deferrals_2004": 7.5,
                "price_unbilled": 3.7,
                "other": 0.6,
            }
            for dn, amt in driver_values_2004.items():
                cur.execute(
                    "INSERT INTO driver_impacts(fy_id, driver_id, base_amount) VALUES(?, ?, ?);",
                    (fy_id, dmap[dn], amt),
                )
        elif y == 2003:
            # For 2003 (explaining change vs 2002) – fill with decoys only.
            for dn in ["base_rates", "volume_weather", "deferrals_2004", "price_unbilled", "other"]:
                cur.execute(
                    "INSERT INTO driver_impacts(fy_id, driver_id, base_amount) VALUES(?, ?, ?);",
                    (fy_id, dmap[dn], rnd_imp()),
                )
        else:
            # Other years – completely random impacts for *all* drivers
            for dn in ["base_rates", "volume_weather", "deferrals_2004", "price_unbilled", "other"]:
                cur.execute(
                    "INSERT INTO driver_impacts(fy_id, driver_id, base_amount) VALUES(?, ?, ?);",
                    (fy_id, dmap[dn], rnd_imp()),
                )

    # Insert a few random driver_adjustments that *do not* affect 2004 volume_weather
    adjustment_reasons = [
        "true_up",
        "reclass",
        "regulatory_asset_amortisation",
        "error_correction",
    ]
    for _ in range(25):
        fy_id = choice(list(fy_map.values()))
        driver_id = choice(list(dmap.values()))
        # Skip the critical pair (2004, volume_weather)
        if fy_id == fy_map[2004] and driver_id == dmap["volume_weather"]:
            continue
        # small random adjustment within +/-2.0
        adj = round(uniform(-2.0, 2.0), 2)
        reason = choice(adjustment_reasons)
        cur.execute(
            "INSERT INTO driver_adjustments(fy_id, driver_id, adj_amount, reason) VALUES(?, ?, ?, ?);",
            (fy_id, driver_id, adj, reason),
        )

    # Populate operating_segments and segment_net_revenue (noise)
    segments = ["Residential", "Commercial", "Industrial", "Wholesale", "Other"]
    cur.executemany("INSERT INTO operating_segments(segment_name) VALUES(?);", [(s,) for s in segments])
    cur.execute("SELECT segment_id, segment_name FROM operating_segments;")
    seg_map = {row[1]: row[0] for row in cur.fetchall()}

    for y in years:
        fy_id = fy_map[y]
        # make sure segment revenues sum to something near total revenue but not exactly (confusing)
        total = _get_net_revenue(cur, fy_id)
        remaining = total
        for s in segments[:-1]:  # allocate 4 segments, leave last as balancing with noise
            share = random() * 0.3  # up to 30% each
            amt = round(total * share, 2)
            remaining -= amt
            cur.execute(
                "INSERT INTO segment_net_revenue(segment_id, fy_id, net_revenue) VALUES(?, ?, ?);",
                (seg_map[s], fy_id, amt),
            )
        # last segment
        cur.execute(
            "INSERT INTO segment_net_revenue(segment_id, fy_id, net_revenue) VALUES(?, ?, ?);",
            (seg_map[segments[-1]], fy_id, round(remaining, 2)),
        )

    conn.commit()


def _get_net_revenue(cur: sqlite3.Cursor, fy_id: int) -> float:
    cur.execute("SELECT net_revenue FROM net_revenue_summary WHERE fy_id = ?;", (fy_id,))
    return cur.fetchone()[0]


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite database file to create.",
    )
    args = parser.parse_args()

    # Remove existing DB to make script idempotent
    if os.path.exists(args.output):
        os.remove(args.output)

    with sqlite3.connect(args.output) as conn:
        build_db(conn)

    print(f"Augmented synthetic database created at: {args.output}")


if __name__ == "__main__":
    main()
