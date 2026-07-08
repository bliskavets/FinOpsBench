import argparse
import sqlite3
import random
from pathlib import Path
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* generator builds a richer SQLite database than the minimal
version created in `synthetic_db_generator.py`.  The new schema introduces
multiple tables, extra issuers, additional years, daily price noise and other
"distractor" information so that the path to the correct answer is longer and
less obvious to an autonomous agent.

Schema (only the core tables are listed; several distractor tables follow):

    issuers
        id              INTEGER PK
        name            TEXT                -- e.g. "Motorola"
        ticker          TEXT                -- e.g. "MOT"

    repurchase_periods
        id              INTEGER PK
        issuer_id       INTEGER  FK -> issuers.id
        label           TEXT                -- "9/30/07 to 10/26/07"
        start_date      TEXT (YYYY-MM-DD)
        end_date        TEXT (YYYY-MM-DD)

    repurchase_transactions
        id              INTEGER PK
        period_id       INTEGER  FK -> repurchase_periods.id
        purchase_type   TEXT                -- 'program' | 'tax_withheld' | etc.
        shares          INTEGER             -- shares purchased in *this* txn
        price_per_share REAL                -- execution price for this txn

    yearly_issuer_repurchase_summary   (pre-computed convenience, *optional*)
        id              INTEGER PK
        issuer_id       INTEGER
        year            INTEGER            -- 2006 / 2007 / 2008 …
        total_shares    INTEGER            -- aggregate of all transactions

Distractor tables
-----------------
    daily_prices              -- noisy daily close prices for several tickers
    exchange_rates            -- fake FX data
    equity_comp_transactions  -- personnel stock-based comp activity (noise)

The answer to the target question –

    "In 2007 what was the percent of the total number of shares purchased
     after 11/24/07?" –

is still retrievable *solely* from `repurchase_*` tables, but the agent will
have to:
    • identify Motorola’s issuer_id,
    • fetch its 2007 repurchase periods starting on/after the cut-off
      date,
    • sum their transactions’ share counts, and
    • divide by the pre-computed (or re-computed) 2007 total.

Other issuers ("DummyCorp", "Fabrikam") and additional years are inserted to
act as red-herrings.
"""

# --------------------------------------------------------------------------------------
# Hard-coded canonical data for MOTOROLA that corresponds to the disclosure in the task
# --------------------------------------------------------------------------------------
MOTOROLA_PERIOD_ROWS = [
    {
        "label": "9/30/07 to 10/26/07",
        "start": "2007-09-30",
        "end": "2007-10-26",
        "total_a": 2_972_951,
        "program": 2_964_225,  # column (c)
        "withheld": 8_726,     # difference (a) – (c)
        "avg_price": 18.84,
    },
    {
        "label": "10/27/07 to 11/23/07",
        "start": "2007-10-27",
        "end": "2007-11-23",
        "total_a": 5_709_917,
        "program": 5_706_600,
        "withheld": 3_317,
        "avg_price": 17.23,
    },
    {
        "label": "11/24/07 to 12/31/07",
        "start": "2007-11-24",
        "end": "2007-12-31",
        "total_a": 25_064_045,
        "program": 25_064_045,
        "withheld": 0,
        "avg_price": 16.04,
    },
]

MOTOROLA_2007_TOTAL = sum(r["total_a"] for r in MOTOROLA_PERIOD_ROWS)  # 33_746_913

# --------------------------------------------------------------------------------------
# Convenience helpers
# --------------------------------------------------------------------------------------

def make_connection(path: Path):
    if path.exists():
        path.unlink()  # deterministic rebuild
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# --------------------------------------------------------------------------------------
# Main generation routine
# --------------------------------------------------------------------------------------

def generate_db(path: Path):
    with make_connection(path) as conn:
        cur = conn.cursor()

        # 1. Core tables -----------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE issuers (
                id     INTEGER PRIMARY KEY AUTOINCREMENT,
                name   TEXT,
                ticker TEXT
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE repurchase_periods (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                issuer_id   INTEGER,
                label       TEXT,
                start_date  TEXT,
                end_date    TEXT,
                FOREIGN KEY (issuer_id) REFERENCES issuers(id)
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE repurchase_transactions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                period_id       INTEGER,
                purchase_type   TEXT,
                shares          INTEGER,
                price_per_share REAL,
                FOREIGN KEY (period_id) REFERENCES repurchase_periods(id)
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE yearly_issuer_repurchase_summary (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                issuer_id    INTEGER,
                year         INTEGER,
                total_shares INTEGER,
                FOREIGN KEY (issuer_id) REFERENCES issuers(id)
            );
            """
        )

        # 2. Distractor tables -----------------------------------------------------
        cur.execute(
            """
            CREATE TABLE daily_prices (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker    TEXT,
                trade_day TEXT,
                close     REAL
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE exchange_rates (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                ccy_pair  TEXT,
                trade_day TEXT,
                rate      REAL
            );
            """
        )
        cur.execute(
            """
            CREATE TABLE equity_comp_transactions (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                issuer_id  INTEGER,
                emp_id     INTEGER,
                txn_date   TEXT,
                shares     INTEGER,
                type       TEXT,
                FOREIGN KEY (issuer_id) REFERENCES issuers(id)
            );
            """
        )

        # 3. Seed issuer master ----------------------------------------------------
        issuers = [
            ("Motorola", "MOT"),
            ("DummyCorp", "DCRP"),
            ("Fabrikam", "FBK"),
        ]
        cur.executemany("INSERT INTO issuers (name, ticker) VALUES (?, ?);", issuers)
        conn.commit()

        # Map of issuer name -> id
        cur.execute("SELECT id, name FROM issuers;")
        issuer_id_map = {name: _id for _id, name in cur.fetchall()}

        mot_id = issuer_id_map["Motorola"]

        # 4. Insert Motorola 2007 periods & transactions --------------------------
        for row in MOTOROLA_PERIOD_ROWS:
            cur.execute(
                """
                INSERT INTO repurchase_periods (issuer_id, label, start_date, end_date)
                VALUES (?, ?, ?, ?);
                """,
                (mot_id, row["label"], row["start"], row["end"]),
            )
            period_id = cur.lastrowid

            # program purchase txn
            cur.execute(
                """
                INSERT INTO repurchase_transactions (period_id, purchase_type, shares, price_per_share)
                VALUES (?, 'program', ?, ?);
                """,
                (period_id, row["program"], row["avg_price"]),
            )
            # tax-withheld txn (if any)
            if row["withheld"]:
                cur.execute(
                    """
                    INSERT INTO repurchase_transactions (period_id, purchase_type, shares, price_per_share)
                    VALUES (?, 'tax_withheld', ?, ?);
                    """,
                    (period_id, row["withheld"], row["avg_price"]),
                )

        # yearly summary for Motorola 2007
        cur.execute(
            """
            INSERT INTO yearly_issuer_repurchase_summary (issuer_id, year, total_shares)
            VALUES (?, 2007, ?);
            """,
            (mot_id, MOTOROLA_2007_TOTAL),
        )

        # 5. Insert *decoy* data for other issuers & years -------------------------
        def random_label(year: int, month: int) -> str:
            start_dt = datetime(year, month, 1)
            end_dt = start_dt + timedelta(days=27)
            return f"{start_dt.strftime('%m/%d/%y')} to {end_dt.strftime('%m/%d/%y')}"

        random.seed(42)
        for issuer_name in ("DummyCorp", "Fabrikam"):
            iid = issuer_id_map[issuer_name]
            for yr in (2006, 2007, 2008):
                yearly_total = 0
                for m in (1, 4, 7, 10):  # four quarters
                    label = random_label(yr, m)
                    start = datetime(yr, m, 1).strftime("%Y-%m-%d")
                    end = (datetime(yr, m, 28)).strftime("%Y-%m-%d")
                    cur.execute(
                        "INSERT INTO repurchase_periods (issuer_id, label, start_date, end_date) VALUES (?, ?, ?, ?);",
                        (iid, label, start, end),
                    )
                    p_id = cur.lastrowid
                    program_shares = random.randint(50_000, 300_000)
                    cur.execute(
                        "INSERT INTO repurchase_transactions (period_id, purchase_type, shares, price_per_share) VALUES (?, 'program', ?, ?);",
                        (p_id, program_shares, round(random.uniform(10.0, 40.0), 2)),
                    )
                    yearly_total += program_shares
                cur.execute(
                    "INSERT INTO yearly_issuer_repurchase_summary (issuer_id, year, total_shares) VALUES (?, ?, ?);",
                    (iid, yr, yearly_total),
                )

        # 6. Populate distractor *daily_prices* ------------------------------------
        tickers = ["MOT", "DCRP", "FBK"]
        base_date = datetime(2007, 1, 1)
        for d in range(365):
            day = base_date + timedelta(days=d)
            if day.weekday() >= 5:  # skip weekends
                continue
            for tk in tickers:
                price = round(random.uniform(10.0, 45.0), 2)
                cur.execute(
                    "INSERT INTO daily_prices (ticker, trade_day, close) VALUES (?, ?, ?);",
                    (tk, day.strftime("%Y-%m-%d"), price),
                )

        # 7. Populate distractor *exchange_rates* ----------------------------------
        for d in range(365):
            day = base_date + timedelta(days=d)
            if day.weekday() >= 5:
                continue
            rate = round(0.80 + random.uniform(-0.05, 0.05), 4)  # fake USD/EUR
            cur.execute(
                "INSERT INTO exchange_rates (ccy_pair, trade_day, rate) VALUES ('USD/EUR', ?, ?);",
                (day.strftime("%Y-%m-%d"), rate),
            )

        conn.commit()

# --------------------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance DB.")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB file to create.")
    args = parser.parse_args()

    output_path = Path(args.output)
    generate_db(output_path)
    print(f"Augmented synthetic database created at {output_path.resolve()}")


if __name__ == "__main__":
    main()
