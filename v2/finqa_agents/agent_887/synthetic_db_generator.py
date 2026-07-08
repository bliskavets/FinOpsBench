import argparse
import sqlite3
import os

"""
This generator creates the minimal SQLite database that is required to
answer the question:
    "What was the net change in airliner count during 2016?"

Only the data that is strictly necessary for computing the answer is
inserted.  We model every change in the fleet as a separate event and
store those events in a single table named `fleet_events`.

Table: fleet_events
-------------------------------------------------------------
 id          INTEGER  PRIMARY KEY
 year        INTEGER  e.g. 2016
 fleet_type  TEXT     e.g. "mainline", "regional"
 event_type  TEXT     e.g. "delivery", "retirement"
 count       INTEGER  number of aircraft affected by the event
-------------------------------------------------------------

To compute the net change for a given (year, fleet_type) one should:
  1. Sum all `count` where event_type == 'delivery'   -> +ve impact
  2. Sum all `count` where event_type == 'retirement' -> -ve impact
  3. Net change = deliveries - retirements

For the 2016 mainline fleet the two rows inserted are:
  (year=2016, fleet_type='mainline', event_type='delivery',   count=55)
  (year=2016, fleet_type='mainline', event_type='retirement', count=71)

Net change = 55 - 71 = -16
"""

def create_db(db_path: str):
    # Remove existing DB if it exists so that reruns produce a fresh copy
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create the schema
    cur.execute(
        """
        CREATE TABLE fleet_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            fleet_type TEXT NOT NULL,
            event_type TEXT NOT NULL CHECK(event_type IN ('delivery', 'retirement', 'storage')),
            count INTEGER NOT NULL CHECK(count >= 0)
        );
        """
    )

    # 2. Insert only the rows needed to answer the question
    events = [
        (2016, 'mainline', 'delivery', 55),
        (2016, 'mainline', 'retirement', 71),
    ]

    cur.executemany(
        "INSERT INTO fleet_events (year, fleet_type, event_type, count) VALUES (?,?,?,?);",
        events,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance SQLite DB for fleet events.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be saved")
    args = parser.parse_args()

    create_db(args.output)


if __name__ == "__main__":
    main()
