import sqlite3
import os
import argparse
import random

"""
More-elaborate synthetic database generator.
The basic version stored the handful of numbers that are strictly required for
answering the question.  In this augmented version we:

1. Normalise the schema further (introduce separate `timeframes`, `currencies`
   tables, etc.).
2. Insert **many more** obligations and random (but plausible) monetary figures
   so that the DB looks noisy and the agent has to pick the right rows.
3. Still keep the crucial figures for the *long-term debt* obligation exactly
   as in the disclosure so that the correct percentage remains 7.0 %.

The final answer must still be derivable but the path is longer because one has
first to resolve the IDs of both the obligation and the timeframe buckets.
"""

# ---------------------------------------------------------------------------
# Helper data
# ---------------------------------------------------------------------------

LONG_TERM_DEBT_FIGURES = {
    "total": 1859,
    "2012": 29,
    "2013-2014": 129,  # <-- drives the 7.0 % answer
    "2015-2016": 396,
    "2017+": 1305,
}

OTHER_OBLIGATION_NAMES = [
    "interest payments on long-term debt",
    "operating leases",
    "purchase obligations",
    "other long-term liabilities",
    "capital lease obligations",
    "environmental remediation reserves",
    "asset retirement obligations",
    "supplier financing arrangements",
]

TIMEFRAME_ROWS = [
    ("total",        None, None, 0),  # sequence_order 0 for convenience
    ("2012",         2012, 2012, 1),
    ("2013-2014",    2013, 2014, 2),
    ("2015-2016",    2015, 2016, 3),
    ("2017+",        2017, None, 4),
    ("2018-2020",    2018, 2020, 5),  # extra noise timeframe
]

CURRENCIES = [
    ("USD", "US Dollar", "$"),
    ("EUR", "Euro",       "€"),
]

# ---------------------------------------------------------------------------
# Schema creation
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE obligations (
            id         INTEGER PRIMARY KEY,
            name       TEXT NOT NULL UNIQUE,
            category   TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE timeframes (
            id              INTEGER PRIMARY KEY,
            label           TEXT NOT NULL UNIQUE,
            year_start      INTEGER,  -- NULL for open ended
            year_end        INTEGER,  -- NULL for open ended
            sequence_order  INTEGER   -- easier ordering in tools
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE currencies (
            code  TEXT PRIMARY KEY,
            name  TEXT,
            symbol TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE obligation_amounts (
            id             INTEGER PRIMARY KEY,
            obligation_id  INTEGER NOT NULL,
            timeframe_id   INTEGER NOT NULL,
            amount_mn      REAL    NOT NULL,
            currency_code  TEXT    NOT NULL,
            FOREIGN KEY (obligation_id) REFERENCES obligations(id),
            FOREIGN KEY (timeframe_id)  REFERENCES timeframes(id),
            FOREIGN KEY (currency_code) REFERENCES currencies(code)
        );
        """
    )

    conn.commit()

# ---------------------------------------------------------------------------
# Populate helpers
# ---------------------------------------------------------------------------

def insert_timeframes(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO timeframes (label, year_start, year_end, sequence_order) VALUES (?,?,?,?)",
        TIMEFRAME_ROWS,
    )
    conn.commit()


def insert_currencies(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO currencies (code, name, symbol) VALUES (?,?,?)",
        CURRENCIES,
    )
    conn.commit()


def insert_obligations_and_amounts(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1) Long-term debt (the target obligation)
    cur.execute(
        "INSERT INTO obligations (name, category) VALUES (?,?)",
        ("long-term debt", "debt"),
    )
    ltd_id = cur.lastrowid

    # Insert amounts for each timeframe in USD *and* a distracting duplicate in EUR
    timeframe_map = {
        row[1]: row[0]  # label -> id
        for row in cur.execute("SELECT id, label FROM timeframes")
    }

    for label, amount in LONG_TERM_DEBT_FIGURES.items():
        tf_id = timeframe_map[label]
        cur.execute(
            "INSERT INTO obligation_amounts (obligation_id, timeframe_id, amount_mn, currency_code) VALUES (?,?,?,?)",
            (ltd_id, tf_id, amount, "USD"),
        )
        # Same number in EUR after applying a fake FX conversion factor (noise)
        eur_amount = round(amount * 0.92, 2)
        cur.execute(
            "INSERT INTO obligation_amounts (obligation_id, timeframe_id, amount_mn, currency_code) VALUES (?,?,?,?)",
            (ltd_id, tf_id, eur_amount, "EUR"),
        )

    # 2) Insert lots of other obligations with random data to add noise
    for name in OTHER_OBLIGATION_NAMES:
        cur.execute(
            "INSERT INTO obligations (name, category) VALUES (?,?)",
            (name, "other"),
        )
        obl_id = cur.lastrowid
        for label, tf_id in timeframe_map.items():
            # Skip EUR for half of them to keep it inconsistent
            usd_amt = round(random.uniform(10, 3000), 2)
            cur.execute(
                "INSERT INTO obligation_amounts (obligation_id, timeframe_id, amount_mn, currency_code) VALUES (?,?,?,?)",
                (obl_id, tf_id, usd_amt, "USD"),
            )
            if random.random() < 0.4:
                cur.execute(
                    "INSERT INTO obligation_amounts (obligation_id, timeframe_id, amount_mn, currency_code) VALUES (?,?,?,?)",
                    (obl_id, tf_id, round(usd_amt * 0.91, 2), "EUR"),
                )
    conn.commit()

# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def generate_database(path: str = "synthetic_finance.db"):
    if os.path.exists(path):
        os.remove(path)
    conn = sqlite3.connect(path)
    try:
        create_schema(conn)
        insert_timeframes(conn)
        insert_currencies(conn)
        insert_obligations_and_amounts(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to write the generated SQLite database.",
    )
    args = parser.parse_args()

    generate_database(args.output)
