import argparse
import sqlite3
from collections import defaultdict

# ---------------------------------------------------------------------------
# Synthetic data for the *augmented* environment
# ---------------------------------------------------------------------------
# We move from a simple, single-row-per-year structure to a multi-row, event-
# level structure.  This increases the hop-count an agent needs to reach the
# answer (it now needs to aggregate event-level rows → yearly total → ratio).
#
# Each tuple = (year, event_name, event_type, pre_tax_loss)
EVENT_DATA = [
    # 2010 totals → 571.1
    (2010, "European Windstorm Xyntia", "windstorm", 200.0),
    (2010, "Chile Earthquake", "earthquake", 171.1),
    (2010, "Queensland Floods", "flood", 200.0),

    # 2011 totals → 1300.4
    (2011, "Tohoku Earthquake", "earthquake", 500.0),
    (2011, "Thai Floods", "flood", 300.4),
    (2011, "US Tornado Super-Outbreak", "tornado", 500.0),

    # 2012 totals → 410.0
    (2012, "Hurricane Sandy", "hurricane", 150.0),
    (2012, "US Drought", "drought", 160.0),
    (2012, "Italian Earthquakes", "earthquake", 100.0),

    # 2013 totals → 195.0
    (2013, "European Floods", "flood", 50.0),
    (2013, "Canada Floods", "flood", 70.0),
    (2013, "Typhoon Haiyan", "typhoon", 75.0),

    # 2014 totals → 62.2
    (2014, "Northeast US Ice Storm", "ice", 20.2),
    (2014, "Southern Plains Flooding", "flood", 42.0),

    # 2015 & 2016 (decoy years to increase noise in the DB)
    (2015, "Hurricane Patricia", "hurricane", 80.0),
    (2015, "European Heat Wave", "heat", 120.0),
    (2016, "Fort McMurray Wildfire", "wildfire", 150.0),
    (2016, "Hurricane Matthew", "hurricane", 200.0),
]

# Additional, unrelated financial metrics to act as distractors
FINANCIAL_METRICS = [
    (2013, "net_income", 250.7),
    (2013, "gross_premiums_written", 6789.4),
    (2014, "net_income", 312.1),
    (2014, "gross_premiums_written", 7001.9),
    (2015, "net_income", 198.3),
]

# ---------------------------------------------------------------------------
# DB creation helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Event-level catastrophe losses (granular)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS catastrophe_events (
            event_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            year           INTEGER NOT NULL,
            event_name     TEXT NOT NULL,
            event_type     TEXT NOT NULL,
            pre_tax_loss   REAL  NOT NULL -- USD millions
        );
        """
    )

    # Yearly aggregated summary.  Populated programmatically from events above.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS annual_catastrophe_summary (
            year           INTEGER PRIMARY KEY,
            total_pre_tax_loss REAL NOT NULL -- USD millions
        );
        """
    )

    # Generic financial metrics (noise)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            year   INTEGER NOT NULL,
            metric TEXT    NOT NULL,
            value  REAL    NOT NULL,
            PRIMARY KEY (year, metric)
        );
        """
    )

    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert granular event rows
    cur.executemany(
        """
        INSERT INTO catastrophe_events (year, event_name, event_type, pre_tax_loss)
        VALUES (?, ?, ?, ?);
        """,
        EVENT_DATA,
    )

    # Compute yearly totals on the fly to guarantee consistency
    totals = defaultdict(float)
    for yr, _name, _type, loss in EVENT_DATA:
        totals[yr] += loss

    cur.executemany(
        """
        INSERT INTO annual_catastrophe_summary (year, total_pre_tax_loss)
        VALUES (?, ?)
        ON CONFLICT(year) DO UPDATE SET total_pre_tax_loss = excluded.total_pre_tax_loss;
        """,
        [(yr, round(val, 2)) for yr, val in totals.items()],
    )

    # Insert extraneous financial metric rows
    cur.executemany(
        """
        INSERT INTO financial_metrics (year, metric, value)
        VALUES (?, ?, ?)
        ON CONFLICT(year, metric) DO UPDATE SET value = excluded.value;
        """,
        FINANCIAL_METRICS,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path of the SQLite DB file to create",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
