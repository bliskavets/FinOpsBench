import argparse
import random
import sqlite3
from typing import List, Tuple

# --------------------------- CONFIGURATION ----------------------------------
YEARS = [2011, 2012, 2013]
EVENT_CODES: List[Tuple[int, str]] = [
    (1, "STOCK_OPT_EX"),  # Cash received from exercise of stock options (of interest)
    (2, "DIVIDEND"),
    (3, "SHARE_REPURCHASE"),
    (4, "MISCELLANEOUS"),
]

#  Aggregate annual cash (USD millions) for the event of interest.  These are
#  ground-truth figures coming from the scenario text.  We will later split
#  them across quarters so that an agent must aggregate them in order to obtain
#  the annual totals.
STOCK_OPT_EX_ANNUAL_TOTAL = {2011: 116.0, 2012: 440.0, 2013: 827.0}

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _split_evenly(total: float, n: int) -> List[float]:
    """Split *total* into *n* positive numbers that sum to *total*.

    For simplicity we do an equal split with minor jitter so that the individual
    quarterly amounts are not identical (adds a bit of distraction).
    """

    base = total / n
    # introduce a small random jitter that will cancel out to zero
    jitters = [random.uniform(-0.5, 0.5) for _ in range(n - 1)]
    jitters.append(-sum(jitters))  # ensure exact sum preservation
    parts = [round(base + j, 2) for j in jitters]
    # Adjust last element to guarantee exact sum when rounded to cents
    parts[-1] = round(total - sum(parts[:-1]), 2)
    return parts

# ---------------------------------------------------------------------------
# DB creation
# ---------------------------------------------------------------------------

def create_database(db_path: str = DB_DEFAULT_PATH):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop existing entities for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS cash_transactions;
        DROP TABLE IF EXISTS quarters;
        DROP TABLE IF EXISTS event_codes;
        """
    )

    # event_codes holds the different kinds of cash events the company can have
    cur.execute(
        """
        CREATE TABLE event_codes (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        )
        """
    )

    # quarters table (one row per fiscal quarter)
    cur.execute(
        """
        CREATE TABLE quarters (
            id INTEGER PRIMARY KEY,
            year INTEGER,
            quarter INTEGER,  -- 1..4
            UNIQUE(year, quarter)
        )
        """
    )

    # cash_transactions table (each row = one cash movement for a quarter and event)
    cur.execute(
        """
        CREATE TABLE cash_transactions (
            id INTEGER PRIMARY KEY,
            quarter_id INTEGER,
            event_code_id INTEGER,
            amount_million REAL,
            currency TEXT,
            FOREIGN KEY(quarter_id) REFERENCES quarters(id),
            FOREIGN KEY(event_code_id) REFERENCES event_codes(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate lookup tables
    # ------------------------------------------------------------------
    cur.executemany("INSERT INTO event_codes (id, name) VALUES (?, ?)", EVENT_CODES)

    # Create rows for every quarter 2010-2014 (noise); only 2011-2013 are needed
    quarter_rows = []
    q_id = 1
    for year in range(2010, 2015):
        for q in range(1, 5):
            quarter_rows.append((q_id, year, q))
            q_id += 1
    cur.executemany("INSERT INTO quarters (id, year, quarter) VALUES (?, ?, ?)", quarter_rows)

    # Helper: fetch quarter_id
    def get_quarter_id(y: int, q: int) -> int:
        cur.execute("SELECT id FROM quarters WHERE year=? AND quarter=?", (y, q))
        return int(cur.fetchone()[0])

    # ------------------------------------------------------------------
    # Populate cash_transactions
    # ------------------------------------------------------------------
    tx_rows = []

    # 1) STOCK_OPT_EX — split annual totals into quarterly figures
    for year, total in STOCK_OPT_EX_ANNUAL_TOTAL.items():
        parts = _split_evenly(total, 4)
        for q_idx, amt in enumerate(parts, start=1):
            tx_rows.append(
                (
                    None,  # id autoincrement
                    get_quarter_id(year, q_idx),
                    1,  # STOCK_OPT_EX
                    amt,
                    "USD",
                )
            )

    # 2) DISTRACTOR events — random amounts that are not relevant
    random.seed(42)
    for year in YEARS:
        for q in range(1, 5):
            quarter_id = get_quarter_id(year, q)
            # Dividend (code 2)
            tx_rows.append((None, quarter_id, 2, round(random.uniform(50, 150), 2), "USD"))
            # Share repurchase (code 3)
            tx_rows.append((None, quarter_id, 3, round(random.uniform(100, 300), 2), "USD"))
            # Miscellaneous other event possibly in EUR just to distract
            tx_rows.append((None, quarter_id, 4, round(random.uniform(10, 90), 2), "EUR"))

    cur.executemany(
        "INSERT INTO cash_transactions (id, quarter_id, event_code_id, amount_million, currency) VALUES (?, ?, ?, ?, ?)",
        tx_rows,
    )

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance DB with multiple tables and distractor data."
    )
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite DB will be stored (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
