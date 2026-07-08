import argparse
import os
import sqlite3
from datetime import date


def create_schema(con: sqlite3.Connection):
    cur = con.cursor()

    # Geography reference table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS geographies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Channel reference table (e.g. wholesale, retail, licensing)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS channels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    # Fact table that stores door counts by geo/channel/date
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS door_counts (
            geo_id INTEGER,
            channel_id INTEGER,
            as_of DATE,
            doors INTEGER NOT NULL,
            PRIMARY KEY (geo_id, channel_id, as_of),
            FOREIGN KEY (geo_id)    REFERENCES geographies(id),
            FOREIGN KEY (channel_id) REFERENCES channels(id)
        );
        """
    )

    con.commit()


def seed_reference_data(cur: sqlite3.Cursor):
    # Populate geographies (including a few irrelevant decoys)
    geos = [
        "united states and canada",
        "europe",
        "japan",
        "asia-pacific",
        "latin america",
        "middle east",
    ]
    cur.executemany("INSERT OR IGNORE INTO geographies (name) VALUES (?);", [(g,) for g in geos])

    # Populate channels
    channels = ["wholesale", "retail", "licensing"]
    cur.executemany("INSERT OR IGNORE INTO channels (name) VALUES (?);", [(c,) for c in channels])


def _geo_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM geographies WHERE LOWER(name)=LOWER(?);", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown geography '{name}'")
    return row[0]


def _channel_id(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("SELECT id FROM channels WHERE LOWER(name)=LOWER(?);", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown channel '{name}'")
    return row[0]


def seed_fact_table(con: sqlite3.Connection):
    cur = con.cursor()
    # Clean fact table for idempotency
    cur.execute("DELETE FROM door_counts;")

    # We will load data for two dates: the relevant 2010-04-03 and a decoy 2011-04-02
    date_2010 = "2010-04-03"
    date_2011 = "2011-04-02"  # decoy

    # Get reference IDs
    us_id = _geo_id(cur, "united states and canada")
    eu_id = _geo_id(cur, "europe")
    jp_id = _geo_id(cur, "japan")
    ap_id = _geo_id(cur, "asia-pacific")
    la_id = _geo_id(cur, "latin america")
    me_id = _geo_id(cur, "middle east")

    wholesale_id = _channel_id(cur, "wholesale")
    retail_id = _channel_id(cur, "retail")
    licensing_id = _channel_id(cur, "licensing")

    # Insert the ground-truth data for wholesale as of 2010-04-03 (values mirror the original table)
    core_rows = [
        (us_id, wholesale_id, date_2010, 4402),
        (eu_id, wholesale_id, date_2010, 4421),
        (jp_id, wholesale_id, date_2010, 117),
        # A couple of extra geographies that contribute 0 on that date to make total calculation trickier
        (ap_id, wholesale_id, date_2010, 0),
    ]

    # Add rows for other channels (irrelevant but noisy)
    noise_rows = [
        (us_id, retail_id, date_2010, 450),
        (eu_id, retail_id, date_2010, 320),
        (jp_id, retail_id, date_2010, 30),
        (ap_id, retail_id, date_2010, 200),
        (us_id, licensing_id, date_2010, 80),
    ]

    # Add future date rows as decoys (wholesale 2011-04-02)
    future_rows = [
        (us_id, wholesale_id, date_2011, 4700),
        (eu_id, wholesale_id, date_2011, 4600),
        (jp_id, wholesale_id, date_2011, 150),
        (la_id, wholesale_id, date_2011, 300),
        (me_id, wholesale_id, date_2011, 210),
    ]

    cur.executemany(
        "INSERT INTO door_counts (geo_id, channel_id, as_of, doors) VALUES (?,?,?,?);",
        core_rows + noise_rows + future_rows,
    )
    con.commit()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB for the distribution-door task"
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored"
    )
    args = parser.parse_args()

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)

    con = sqlite3.connect(args.output)
    try:
        create_schema(con)
        with con:
            seed_reference_data(con.cursor())
        seed_fact_table(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
