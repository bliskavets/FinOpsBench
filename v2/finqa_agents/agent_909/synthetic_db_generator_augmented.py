import argparse
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

"""
This augmented DB generator enriches the minimal schema that existed in the
simple environment.  The goal is to introduce a more realistic – and therefore
noisier – representation of share-repurchase information while *preserving* the
exact pieces of data required to answer the original question.

Schema overview
===============
1. periods
   --------
   id              INTEGER  primary-key
   period_label    TEXT     "10/2/05 to 10/29/05" style string (human readable)
   start_date      TEXT     ISO date (YYYY-MM-DD)
   end_date        TEXT     ISO date (YYYY-MM-DD)

2. purchases
   --------------
   id              INTEGER  primary-key
   period_id       INTEGER  FK → periods.id
   purchase_type   TEXT     ENUM('repurchase_program',
                                 'employee_withholding',
                                 'option_exercise',
                                 'treasury_management')
   shares          INTEGER  number of shares purchased in this sub-category
   avg_price       REAL     average price paid per share (USD) **within this
                            sub-category**

   NOTE: Multiple rows can exist per reporting period.  The correct answer is
   *only* encoded in the row with purchase_type == 'repurchase_program'.
   Additional rows act as distractors.

3. authorisations  (distractor table – not required to solve the task)
   --------------
   id              INTEGER primary-key
   board_date      TEXT   date when board approved a new authorisation
   authorised_usd  INTEGER size of the authorisation (USD)

4. fx_rates  (distractor table – not required)
   ---------
   date            TEXT    ISO date
   currency        TEXT    ISO currency code
   usd_rate        REAL    USD per 1 unit of `currency`

The populated data purposefully contains multiple irrelevant rows so that an
agent needs to choose the right abstraction/tools rather than performing a
simple table scan.
"""


TARGET_PERIODS = [
    # (label, start_date, end_date)
    ("10/2/05 to 10/29/05", "2005-10-02", "2005-10-29"),
    ("10/30/05 to 11/26/05", "2005-10-30", "2005-11-26"),
    ("11/27/05 to 12/31/05", "2005-11-27", "2005-12-31"),
]

# ––––– correct numbers that will eventually lead to the answer –––––
CORRECT_PURCHASES = {
    "10/2/05 to 10/29/05": {
        "shares": 5_506_400,
        "avg_price": 21.16,
    },
    "10/30/05 to 11/26/05": {
        "shares": 4_968_768,
        "avg_price": 22.59,
    },
    "11/27/05 to 12/31/05": {
        "shares": 5_824_970,
        "avg_price": 23.26,
    },
}

# Extra bogus periods to make the DB larger (distractors)
EXTRA_PERIOD_COUNT = 5


def random_date(start: datetime, end: datetime) -> datetime:
    """Return a random datetime within [start, end]."""
    delta = end - start
    return start + timedelta(seconds=random.randint(0, int(delta.total_seconds())))


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS periods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_label TEXT UNIQUE NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS purchases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id INTEGER NOT NULL,
            purchase_type TEXT NOT NULL,
            shares INTEGER NOT NULL,
            avg_price REAL NOT NULL,
            FOREIGN KEY (period_id) REFERENCES periods(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS authorisations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            board_date TEXT NOT NULL,
            authorised_usd INTEGER NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fx_rates (
            date TEXT NOT NULL,
            currency TEXT NOT NULL,
            usd_rate REAL NOT NULL,
            PRIMARY KEY (date, currency)
        );
        """
    )

    conn.commit()


def populate_core_periods(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert the periods that matter for the answer
    for label, start, end in TARGET_PERIODS:
        cur.execute(
            "INSERT OR IGNORE INTO periods (period_label, start_date, end_date) VALUES (?,?,?);",
            (label, start, end),
        )

    # Insert additional irrelevant periods to increase search space
    base_start = datetime(2004, 1, 1)
    for _ in range(EXTRA_PERIOD_COUNT):
        rand_start = random_date(base_start, datetime(2004, 12, 1))
        rand_end = rand_start + timedelta(days=27)
        label = rand_start.strftime("%m/%d/%y") + " to " + rand_end.strftime("%m/%d/%y")
        cur.execute(
            "INSERT OR IGNORE INTO periods (period_label, start_date, end_date) VALUES (?,?,?);",
            (label, rand_start.date().isoformat(), rand_end.date().isoformat()),
        )

    conn.commit()


def populate_purchase_rows(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Retrieve mapping from period_label to id
    cur.execute("SELECT id, period_label FROM periods;")
    mapping = {label: pid for pid, label in cur.fetchall()}

    # 1. Correct rows (purchase_type = 'repurchase_program')
    for label, data in CORRECT_PURCHASES.items():
        cur.execute(
            """
            INSERT INTO purchases (period_id, purchase_type, shares, avg_price)
            VALUES (?,?,?,?);
            """,
            (
                mapping[label],
                "repurchase_program",
                data["shares"],
                data["avg_price"],
            ),
        )

    # 2. Distractor rows – same periods but different purchase types
    purchase_types = [
        "employee_withholding",
        "option_exercise",
        "treasury_management",
    ]

    for label in CORRECT_PURCHASES.keys():
        for p_type in purchase_types:
            # create small random numbers that should *not* influence the final answer
            shares = random.randint(100, 10_000)
            avg_price = round(random.uniform(5.0, 80.0), 2)
            cur.execute(
                """
                INSERT INTO purchases (period_id, purchase_type, shares, avg_price)
                VALUES (?,?,?,?);
                """,
                (mapping[label], p_type, shares, avg_price),
            )

    # 3. Distractor rows for irrelevant periods
    cur.execute("SELECT id FROM periods WHERE period_label NOT IN ({})".format(
        ",".join(["?"] * len(CORRECT_PURCHASES))
    ), tuple(CORRECT_PURCHASES.keys()))
    other_period_ids = [row[0] for row in cur.fetchall()]

    for pid in other_period_ids:
        for p_type in ["repurchase_program", "employee_withholding"]:
            shares = random.randint(50_000, 2_000_000)
            avg_price = round(random.uniform(10.0, 90.0), 2)
            cur.execute(
                "INSERT INTO purchases (period_id, purchase_type, shares, avg_price) VALUES (?,?,?,?);",
                (pid, p_type, shares, avg_price),
            )

    conn.commit()


def populate_distractor_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Example authorisations rows
    authorisations = [
        ("2005-05-18", 4_000_000_000),
        ("2003-08-12", 1_500_000_000),
        ("2006-02-20", 3_000_000_000),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO authorisations (board_date, authorised_usd) VALUES (?,?);",
        authorisations,
    )

    # FX rates for a couple of random dates/currencies (pure noise)
    fx_rows = []
    for d in ["2005-10-03", "2005-10-17", "2005-11-07"]:
        for cur_code, rate in [("EUR", 1.18), ("GBP", 1.75), ("JPY", 0.0091)]:
            fx_rows.append((d, cur_code, rate + random.uniform(-0.05, 0.05)))
    cur.executemany(
        "INSERT OR IGNORE INTO fx_rates (date, currency, usd_rate) VALUES (?,?,?);",
        fx_rows,
    )

    conn.commit()


def create_augmented_database(db_path: str):
    # Ensure parent directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)

    create_schema(conn)
    populate_core_periods(conn)
    populate_purchase_rows(conn)
    populate_distractor_tables(conn)

    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance sqlite DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
