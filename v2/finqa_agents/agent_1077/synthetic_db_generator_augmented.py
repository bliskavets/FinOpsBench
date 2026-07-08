import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py

This *augmented* generator builds a richer SQLite database than the minimal
version used in the first part of the task.  The schema is split across several
inter-related tables so that retrieving the two numbers needed to answer the
question requires multiple joins (or several helper tools).

Schema overview
===============
1. securities
   ├─ id            INTEGER  PK
   ├─ ticker        TEXT     e.g. "CLASSA", "XYZ"
   ├─ share_class   TEXT     e.g. "A", "B"
   └─ name          TEXT     (descriptive only)

2. reporting_periods
   ├─ id            INTEGER  PK
   ├─ security_id   FK → securities(id)
   ├─ year          INTEGER  fiscal year
   ├─ quarter       TEXT     "Q1" – "Q4"
   └─ period_end    TEXT     ISO date YYYY-MM-DD

3. quarterly_high_low
   ├─ id            INTEGER  PK
   ├─ period_id     FK → reporting_periods(id)
   ├─ metric        TEXT     "high" | "low"
   └─ price         REAL

4. daily_prices
   ├─ id            INTEGER  PK
   ├─ security_id   FK → securities(id)
   ├─ trade_date    TEXT     ISO date
   └─ close         REAL

Besides the rows strictly necessary to compute the answer, we inject *distractor*
securities, periods and prices so that an agent must pick the proper path.
"""

def build_database(db_path: Path) -> None:
    with sqlite3.connect(db_path) as con:
        cur = con.cursor()

        # ------------------------------------------------------------------
        # 1. securities
        # ------------------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS securities (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker       TEXT NOT NULL,
                share_class  TEXT NOT NULL,
                name         TEXT
            );
            """
        )

        securities_rows = [
            ("CLASSA", "A", "Acme Communications – Class A"),   # <-- relevant
            ("CLASSB", "B", "Acme Communications – Class B"),   # distractor
            ("XYZ",    "A", "XYZ Holdings"),                   # distractor
        ]
        cur.executemany(
            """INSERT INTO securities (ticker, share_class, name) VALUES (?, ?, ?);""",
            securities_rows,
        )

        # Grab PKs so that later inserts are deterministic.
        cur.execute("SELECT id, ticker FROM securities;")
        security_id_map = {ticker: sid for sid, ticker in cur.fetchall()}

        # ------------------------------------------------------------------
        # 2. reporting_periods
        # ------------------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS reporting_periods (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                security_id  INTEGER NOT NULL,
                year         INTEGER NOT NULL,
                quarter      TEXT    NOT NULL,
                period_end   TEXT    NOT NULL,
                FOREIGN KEY (security_id) REFERENCES securities(id)
            );
            """
        )

        periods_rows = [
            # Relevant period for the answer
            (security_id_map["CLASSA"], 2007, "Q4", "2007-12-31"),

            # Other quarters for the same security (noise)
            (security_id_map["CLASSA"], 2007, "Q3", "2007-09-30"),
            (security_id_map["CLASSA"], 2008, "Q1", "2008-03-31"),

            # Periods for other securities (more noise)
            (security_id_map["XYZ"], 2007, "Q4", "2007-12-31"),
        ]
        cur.executemany(
            """
            INSERT INTO reporting_periods (security_id, year, quarter, period_end)
            VALUES (?, ?, ?, ?);
            """,
            periods_rows,
        )

        # Map (security, year, quarter) ➔ period_id
        cur.execute("""
            SELECT id, security_id, year, quarter
            FROM reporting_periods;
        """)
        period_map = {}
        for pid, sec_id, yr, q in cur.fetchall():
            period_map[(sec_id, yr, q)] = pid

        # ------------------------------------------------------------------
        # 3. quarterly_high_low
        # ------------------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS quarterly_high_low (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                period_id INTEGER NOT NULL,
                metric    TEXT    NOT NULL,  -- 'high' or 'low'
                price     REAL    NOT NULL,
                FOREIGN KEY (period_id) REFERENCES reporting_periods(id)
            );
            """
        )

        qhl_rows = [
            # Relevant high & low for CLASSA 2007-Q4
            (period_map[(security_id_map["CLASSA"], 2007, "Q4")], "high", 46.53),
            (period_map[(security_id_map["CLASSA"], 2007, "Q4")], "low", 40.08),

            # Other metrics (noise)
            (period_map[(security_id_map["CLASSA"], 2007, "Q3")], "high", 45.45),
            (period_map[(security_id_map["CLASSA"], 2007, "Q3")], "low", 36.34),
            (period_map[(security_id_map["XYZ"],    2007, "Q4")], "high", 123.45),
            (period_map[(security_id_map["XYZ"],    2007, "Q4")], "low",  98.76),
        ]
        cur.executemany(
            """
            INSERT INTO quarterly_high_low (period_id, metric, price)
            VALUES (?, ?, ?);
            """,
            qhl_rows,
        )

        # ------------------------------------------------------------------
        # 4. daily_prices
        # ------------------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS daily_prices (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                security_id INTEGER NOT NULL,
                trade_date  TEXT    NOT NULL,
                close       REAL    NOT NULL,
                FOREIGN KEY (security_id) REFERENCES securities(id)
            );
            """
        )

        daily_rows = [
            # We need the closing price on 2008-02-29 for CLASSA
            (security_id_map["CLASSA"], "2008-02-28", 38.90),  # neighbouring date
            (security_id_map["CLASSA"], "2008-02-29", 38.44),  # <-- relevant
            (security_id_map["CLASSA"], "2008-03-03", 39.10),

            # Distractor daily prices for other securities / dates
            (security_id_map["XYZ"],    "2008-02-29",  77.77),
            (security_id_map["CLASSB"], "2008-02-29",  40.01),
        ]
        cur.executemany(
            """
            INSERT INTO daily_prices (security_id, trade_date, close)
            VALUES (?, ?, ?);
            """,
            daily_rows,
        )

        con.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be written")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start from a clean slate

    build_database(db_path)
    print(f"Synthetic augmented database created ➜ {db_path.resolve()}")


if __name__ == "__main__":
    main()
