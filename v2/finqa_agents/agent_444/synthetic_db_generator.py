import argparse
import sqlite3
from datetime import date

# ---------------------------------------------------------------------------
#  Synthetic database generator for the "total shares issued 2014-2016" task
# ---------------------------------------------------------------------------
#  We model disclosure rows as *events* recorded in a single table.  Only the
#  minimal information needed to solve the task is stored: whether the row is
#  a balance snapshot or an issuance event, the number of shares in the first
#  numeric column of the disclosure, an ISO-formatted event date (we keep just
#  the calendar year granularity) and a free-form description.
#
#  ┌──────────────────────── synthetic_finance.db ──────────────────────────┐
#  │  share_events                                                        │
#  │  ───────────────────────────────────────────────────────────────────── │
#  │  id            INTEGER   primary key autoincrement                   │
#  │  event_type    TEXT      -- "balance" | "issuance"                  │
#  │  shares        INTEGER   -- first numeric column in the disclosure   │
#  │  event_date    TEXT      -- YYYY-MM-DD  (we store just the year)      │
#  │  description   TEXT                                                     │
#  └───────────────────────────────────────────────────────────────────────┘
#
#  Only the six *issuance* rows that influence the final answer are seeded.
#  Balance snapshots are omitted at this stage; they will appear in the
#  augmented version of the environment.
# ---------------------------------------------------------------------------

# Hard-coded disclosure events that represent share issuances between
# 2014-01-01 and 2016-12-31 (inclusive).
ISSUANCE_ROWS = [
    # (shares, iso_date, description)
    (178,    "2014-05-01", "exercise of stock options – issuance of other stock awards and other"),
    (20480,  "2014-10-15", "exercise of warrants"),
    (221666, "2014-11-30", "issuance of common stock to sponsors"),
    # 2015 – year inferred from context in the disclosure.
    (592898, "2015-07-02", "acquisition of Kraft Foods Group Inc."),
    # 2016
    (2338,   "2016-03-18", "exercise of stock options – issuance of other stock awards and other"),
    (4555,   "2016-09-25", "exercise of stock options – issuance of other stock awards and other"),
]


def create_schema(conn: sqlite3.Connection) -> None:
    """Create the single table we need for this stage."""
    conn.executescript(
        """
        DROP TABLE IF EXISTS share_events;
        CREATE TABLE share_events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type  TEXT    NOT NULL,
            shares      INTEGER NOT NULL,
            event_date  TEXT    NOT NULL,
            description TEXT    NOT NULL
        );
        """
    )


def seed_data(conn: sqlite3.Connection) -> None:
    """Insert the pre-defined issuance rows."""
    conn.executemany(
        """
        INSERT INTO share_events (event_type, shares, event_date, description)
        VALUES ("issuance", ?, ?, ?);
        """,
        ISSUANCE_ROWS,
    )
    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate the synthetic finance SQLite DB for share issuance question."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        seed_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
