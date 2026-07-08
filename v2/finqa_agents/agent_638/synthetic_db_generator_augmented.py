import argparse
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
This *augmented* version of the synthetic-database generator builds a richer
schema with extra tables and many additional (distractor) rows so that the
answer is still present but hidden inside a more realistic financial data
model.

The original implementation contained a bug in the FX-rates population logic:
`fx_date` never changed inside the loop, leading to repeated PRIMARY-KEY
collisions and therefore a `sqlite3.IntegrityError` (UNIQUE constraint
violation).  This revision fixes the problem by correctly offsetting the base
ISO date with `datetime.timedelta` for each day generated, ensuring that every
( fx_date , from_ccy , to_ccy ) triple is unique.
"""

###############################################################################
# Helper functions                                                            #
###############################################################################

def _connect(db_path: Path) -> sqlite3.Connection:
    """Open a SQLite connection (creating/overwriting the file)."""
    return sqlite3.connect(db_path)


def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop any prior artefacts so multiple runs remain idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS fx_rates;
        DROP TABLE IF EXISTS debt_payments;
        DROP TABLE IF EXISTS instruments;
        """
    )

    # Table: instruments
    cur.execute(
        """
        CREATE TABLE instruments (
            instrument_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name           TEXT UNIQUE NOT NULL,
            category       TEXT NOT NULL,
            issuer_country TEXT NOT NULL
        );
        """
    )

    # Table: debt_payments (long-term AND short-term)
    cur.execute(
        """
        CREATE TABLE debt_payments (
            payment_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            instrument_id  INTEGER NOT NULL,
            fiscal_year    INTEGER NOT NULL,
            amount_mn      REAL    NOT NULL,
            currency       TEXT    NOT NULL DEFAULT 'USD',
            last_updated   TEXT    NOT NULL,
            comment        TEXT,
            FOREIGN KEY (instrument_id) REFERENCES instruments(instrument_id)
        );
        """
    )

    # Table: fx_rates (pure distraction)
    cur.execute(
        """
        CREATE TABLE fx_rates (
            fx_date   TEXT NOT NULL,
            from_ccy  TEXT NOT NULL,
            to_ccy    TEXT NOT NULL,
            rate      REAL NOT NULL,
            PRIMARY KEY (fx_date, from_ccy, to_ccy)
        );
        """
    )

    conn.commit()


def _populate_instruments(conn: sqlite3.Connection) -> dict:
    """Insert a fixed list of instruments. Returns a mapping name→id."""
    instrument_rows = [
        # Required instruments first (for deterministic IDs)
        ("dealer remarketable securities", "long-term debt", "USA"),
        ("medium-term notes",              "long-term debt", "USA"),
        # Extra instruments for noise
        ("convertible notes",              "long-term debt", "USA"),
        ("ESOP debt",                      "employee benefit", "USA"),
        ("floating rate notes",            "long-term debt", "USA"),
        ("commercial paper",               "short-term debt", "USA"),
        ("euro-bonds",                     "long-term debt", "DEU"),
        ("yen private placement",          "long-term debt", "JPN"),
        ("shelf registration debt",        "long-term debt", "USA"),
        ("operating leases",               "lease liability", "USA"),
        ("equipment loans",                "long-term debt", "USA"),
        ("green bonds",                    "long-term debt", "USA"),
    ]

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO instruments(name, category, issuer_country) VALUES (?, ?, ?);",
        instrument_rows,
    )
    conn.commit()

    # Build mapping {name: id}
    mapping = {
        name: row[0]
        for row in cur.execute("SELECT instrument_id, name FROM instruments;")
        for name in [row[1]]
    }
    return mapping


def _populate_debt_payments(conn: sqlite3.Connection, name_to_id: dict):
    """Insert debt payment rows, including distractors."""
    cur = conn.cursor()
    now_iso = datetime.utcnow().isoformat(timespec="seconds")

    records = []

    # --- Core rows needed for the answer (2006) ---
    records.append(
        (name_to_id["dealer remarketable securities"], 2006, 350.0, "USD", now_iso,
         "Mandatory redemption amount – source 10-K")
    )
    records.append(
        (name_to_id["medium-term notes"], 2006, 62.0, "USD", now_iso,
         "Current portion due to put provision")
    )

    # --- Add same instruments for other fiscal years with pseudo-random amounts ---
    other_years = [2004, 2005, 2007, 2008, 2009, 2010]
    for year in other_years:
        random.seed(f"dealer_{year}")
        amount_dealer = round(random.uniform(20, 600), 2)
        records.append(
            (name_to_id["dealer remarketable securities"], year, amount_dealer, "USD", now_iso, None)
        )

        random.seed(f"mtn_{year}")
        amount_mtn = round(random.uniform(10, 150), 2)
        records.append(
            (name_to_id["medium-term notes"], year, amount_mtn, "USD", now_iso, None)
        )

    # --- Insert many distractor instruments across many years ---
    extra_years = list(range(2003, 2012))
    for instr_name in [
        "convertible notes",
        "ESOP debt",
        "floating rate notes",
        "commercial paper",
        "euro-bonds",
        "yen private placement",
        "shelf registration debt",
        "operating leases",
        "equipment loans",
        "green bonds",
    ]:
        for yr in extra_years:
            random.seed(f"{instr_name}_{yr}")
            amt = round(random.uniform(5, 800), 2)
            ccy = "USD" if random.random() < 0.7 else random.choice(["EUR", "JPY", "GBP"])
            records.append(
                (name_to_id[instr_name], yr, amt, ccy, now_iso, "generated for stress test")
            )

    # Bulk insert
    cur.executemany(
        """
        INSERT INTO debt_payments(
            instrument_id, fiscal_year, amount_mn, currency, last_updated, comment
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        records,
    )
    conn.commit()


def _populate_fx_rates(conn: sqlite3.Connection):
    """Insert dummy FX-rate data (not needed to solve the task).

    FIXED BUG: We now generate a *unique* `fx_date` for each day in the year so
    that the compound PRIMARY KEY (fx_date, from_ccy, to_ccy) is never
    duplicated.
    """
    cur = conn.cursor()
    base_date = datetime(2006, 1, 1)
    rows = []
    for day_offset in range(365):
        cur_date = base_date + timedelta(days=day_offset)
        date_str = cur_date.strftime("%Y-%m-%d")

        # Simplified – fixed rates with tiny random noise for realism
        random.seed(f"EURUSD_{date_str}")
        rows.append((date_str, "EUR", "USD", 1.20 + random.uniform(-0.02, 0.02)))

        random.seed(f"JPYUSD_{date_str}")
        rows.append((date_str, "JPY", "USD", 0.009 + random.uniform(-0.0002, 0.0002)))

    cur.executemany("INSERT INTO fx_rates VALUES (?, ?, ?, ?);", rows)
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination SQLite file (will be overwritten).",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    with _connect(db_path) as conn:
        _create_schema(conn)
        mapping = _populate_instruments(conn)
        _populate_debt_payments(conn, mapping)
        _populate_fx_rates(conn)

    print(f"Augmented synthetic database created at: {db_path.resolve()}")


if __name__ == "__main__":
    main()
