import sqlite3
import argparse
from pathlib import Path

"""
Synthetic database generator (basic version)
Creates a lightweight SQLite database that stores the mortgage repurchase-liability
roll-forward figures that are needed to answer the question.

Schema (very small on purpose – will become more complex in the augmented version)
--------------------------------------------------------------------------
repurchase_liability_rollforward
    id          INTEGER PRIMARY KEY AUTOINCREMENT
    year        INTEGER                 -- fiscal year (e.g., 2013)
    line_item   TEXT                    -- e.g. "repurchase liability at end of period"
    amount_mm   INTEGER                 -- amount (in millions, signed)

Only the rows strictly necessary to compute the requested answer are inserted, but
nothing prevents adding more rows/years if desired later on.
"""


ROLLFORWARD_DATA = [
    # year, line_item, amount in millions (signed integer)
    (2014, "repurchase liability at beginning of period", 681),
    (2014, "net realized gains/(losses)", 53),
    (2014, "reclassification to litigation reserve", 0),  # none in 2014
    (2014, "(benefit)/provision for repurchase", -459),
    (2014, "repurchase liability at end of period", 275),

    (2013, "repurchase liability at beginning of period", 2811),
    (2013, "net realized gains/(losses)", -1561),
    (2013, "reclassification to litigation reserve", -179),  # **needed for the answer**
    (2013, "(benefit)/provision for repurchase", -390),
    (2013, "repurchase liability at end of period", 681),     # **needed for the answer**

    (2012, "repurchase liability at beginning of period", 3557),
    (2012, "net realized gains/(losses)", -1158),
    (2012, "reclassification to litigation reserve", 0),
    (2012, "(benefit)/provision for repurchase", 412),
    (2012, "repurchase liability at end of period", 2811),
]


def create_database(db_path: Path) -> None:
    """Create the SQLite DB and populate it with the roll-forward data."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Drop table if it exists so script can be re-run idempotently during tests.
        cur.execute("DROP TABLE IF EXISTS repurchase_liability_rollforward;")

        cur.execute(
            """
            CREATE TABLE repurchase_liability_rollforward (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL,
                line_item TEXT NOT NULL,
                amount_mm INTEGER NOT NULL
            );
            """
        )

        cur.executemany(
            "INSERT INTO repurchase_liability_rollforward (year, line_item, amount_mm) VALUES (?, ?, ?);",
            ROLLFORWARD_DATA,
        )

        conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    create_database(db_path)
    print(f"Synthetic finance database created at {db_path}")


if __name__ == "__main__":
    main()
