import argparse
import os
import sqlite3
from datetime import datetime, timedelta
import random


#####################################################################
# Synthetic *augmented* database generator
# ---------------------------------------
# Creates a richer schema than the minimal DB used in the first phase
# so that agentic models need to navigate through additional (mostly
# irrelevant) information.  Nevertheless, the key information that is
# required to solve the task – the outstanding number of *non-vested
# incentive/performance unit shares* on 2010-12-31 and on 2011-12-31 –
# is still present in the data.
#####################################################################

def create_database(db_path: str):
    """Create the augmented SQLite database at *db_path*.  If a database
    already exists at that location it will be replaced.
    """
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1) Static lookup table with the different equity share categories
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE share_types (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            code        TEXT    UNIQUE NOT NULL,    -- machine-friendly identifier
            description TEXT               NOT NULL -- human description
        )
        """
    )

    share_types = [
        ("NIPU", "Non-vested incentive/performance unit shares"),
        ("RSU", "Non-vested restricted stock/unit shares"),
        ("DSU", "Deferred stock units"),
        ("ESPP", "Employee stock purchase plan authorised shares"),
    ]
    cur.executemany("INSERT INTO share_types (code, description) VALUES (?, ?)", share_types)

    # Helper to obtain the auto IDs that SQLite assigned.
    type_id_map = {
        code: cur.execute("SELECT id FROM share_types WHERE code = ?", (code,)).fetchone()[0]
        for code, _ in share_types
    }

    # ------------------------------------------------------------------
    # 2) Main fact table with snapshot information for each share type
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE share_snapshots (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            type_id       INTEGER  NOT NULL REFERENCES share_types(id),
            report_date   TEXT     NOT NULL,              -- YYYY-MM-DD
            share_count   INTEGER  NOT NULL,              -- number of shares *in thousands*
            source_doc    TEXT     DEFAULT 'synthetic',   -- doc reference (noise)
            UNIQUE(type_id, report_date)
        )
        """
    )

    # --------------
    # Helper lambdas
    # --------------
    def add_snapshot(code: str, date: str, count: int):
        cur.execute(
            "INSERT OR IGNORE INTO share_snapshots (type_id, report_date, share_count) VALUES (?,?,?)",
            (type_id_map[code], date, count),
        )

    # ------------------------------------------------------------------
    # 3) Populate *relevant* rows for NIPU (the ones our question needs)
    # ------------------------------------------------------------------
    add_snapshot("NIPU", "2010-12-31", 363)
    add_snapshot("NIPU", "2011-12-31", 830)

    # ------------------------------------------------------------------
    # 4) Add a lot of *distractor* data – quarterly snapshots for 2008-2014
    #    for all share types, generated via a noisy random walk so that
    #    an agent cannot easily spot the two magic numbers.
    # ------------------------------------------------------------------
    start_date = datetime(2008, 1, 1)
    end_date = datetime(2014, 12, 31)

    date = start_date
    random.seed(42)

    # seeds for a crude random-walk baseline value per share type
    baseline = {
        "NIPU": 300,
        "RSU": 2000,
        "DSU": 50,
        "ESPP": 33000,
    }

    while date <= end_date:
        # use the last business day of the quarter for the snapshot
        quarter_last_day = (date.replace(day=1) + timedelta(days=90)) - timedelta(days=1)
        q_date = quarter_last_day.strftime("%Y-%m-%d")
        for code in baseline.keys():
            # Skip the two dates we have already inserted for NIPU so that
            # the correct values remain intact.
            if code == "NIPU" and q_date in {"2010-12-31", "2011-12-31"}:
                continue

            # random walk around the baseline, keep values in sensible bounds
            delta = random.randint(-50, 50) if code != "DSU" else random.randint(-5, 5)
            baseline[code] = max(10, baseline[code] + delta)
            add_snapshot(code, q_date, baseline[code])

        # move to the first day of the next quarter
        month = ((date.month - 1) // 3 + 1) * 3 + 1  # 1,4,7,10 -> next quarter starts 4,7,10,1
        year = date.year + (1 if month > 12 else 0)
        if month > 12:
            month -= 12
        date = datetime(year, month, 1)

    # ------------------------------------------------------------------
    # 5) Additional noise tables (never used by the tools)               
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE grant_activity (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            type_id       INTEGER NOT NULL REFERENCES share_types(id),
            activity_date TEXT    NOT NULL,
            granted       INTEGER DEFAULT 0,
            vested        INTEGER DEFAULT 0,
            forfeited     INTEGER DEFAULT 0,
            cash_settled  INTEGER DEFAULT 0
        )
        """
    )

    # Populate with meaningless random rows for 2009-2013
    for year in range(2009, 2014):
        for code in ("NIPU", "RSU", "DSU"):
            cur.execute(
                "INSERT INTO grant_activity (type_id, activity_date, granted, vested, forfeited) VALUES (?,?,?,?,?)",
                (
                    type_id_map[code],
                    f"{year}-03-15",
                    random.randint(10, 800),
                    random.randint(0, 400),
                    random.randint(0, 100),
                ),
            )

    # Commit and close connection
    conn.commit()
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented synthetic SQLite database will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)
