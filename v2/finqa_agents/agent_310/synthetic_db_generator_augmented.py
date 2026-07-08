import argparse
import os
import sqlite3
from datetime import date

"""
Synthetic Database Generator – Augmented Version
================================================
This *augmented* generator purposefully constructs a **richer and noisier**
SQLite database than the minimal version created in `synthetic_db_generator.py`.
The goal is to lengthen the reasoning chain required to answer the target
question while still keeping that answer derivable in a deterministic way.

Key design choices for extra complexity
--------------------------------------
1. Multiple equity–based compensation plans are inserted.  Only ONE of them –
   the *Performance Incentive Restricted Stock Plan* – is relevant to the
   question, but the presence of additional plans produces distracting
   records.
2. Instead of persisting the "non-vested balance" for 31-Dec-2006 directly, we
   store the *events* (grants, vestings, forfeitures) that occurred during the
   year.  An agent must aggregate these events (starting from the opening
   balance) to compute the desired figure (16 291 shares).
3. Reservation balances are recorded for multiple dates and for multiple
   plans, again introducing potential traps.
4. Extra tables (e.g., `employees`, `share_prices`) are added even though they
   are not necessary for the correct solution.  They act as red herrings.

Schema (v2 – augmented)
-----------------------
plans
    plan_id           INTEGER PRIMARY KEY
    plan_code         TEXT UNIQUE      Short mnemonic (e.g., 'RS', 'ESP')
    name              TEXT             Verbose description
    inception_date    TEXT             ISO date when the plan started

plan_reservations
    id                INTEGER PRIMARY KEY
    plan_id           INTEGER  FK → plans.plan_id
    reservation_date  TEXT     ISO date
    shares_reserved   INTEGER

 equity_events
    id                INTEGER PRIMARY KEY
    plan_id           INTEGER  FK → plans.plan_id
    event_date        TEXT     ISO date
    event_type        TEXT     ('grant', 'vest', 'forfeit', 'opening_balance')
    shares            INTEGER  *positive* magnitude of shares involved

employees               -- distractor
share_prices            -- distractor
"""

DEFAULT_DB = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Ground-truth constants derived from the scenario
# ---------------------------------------------------------------------------
RS_PLAN_NAME = "Performance Incentive Restricted Stock Plan"
RS_PLAN_CODE = "RS"
RS_OPENING_BALANCE_2005 = 15_052  # non-vested at 31-Dec-2005 (opening balance for 2006)
RS_2006_GRANT          = 18_698
RS_2006_VEST           = 15_685
RS_2006_FORFEIT        = 1_774
RS_RESERVED_2006       = 659_000  # shares reserved @ 31-Dec-2006

# Additional noisy plans -----------------------------------------------------
ESP_PLAN_NAME = "Employee Stock Purchase Plan"
ESP_PLAN_CODE = "ESP"
ESP_RESERVED_2006 = 400_000

PS_PLAN_NAME = "Profit Sharing & Savings Plan"
PS_PLAN_CODE = "PSP"
PS_RESERVED_2006 = 1_061_000


# ---------------------------------------------------------------------------
# Helper – create & populate database
# ---------------------------------------------------------------------------

def build_db(db_path: str = DEFAULT_DB):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Enable FK enforcement
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    # Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE plans (
            plan_id        INTEGER PRIMARY KEY,
            plan_code      TEXT UNIQUE,
            name           TEXT NOT NULL,
            inception_date TEXT
        );

        CREATE TABLE plan_reservations (
            id               INTEGER PRIMARY KEY,
            plan_id          INTEGER NOT NULL,
            reservation_date TEXT NOT NULL,
            shares_reserved  INTEGER NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );

        CREATE TABLE equity_events (
            id          INTEGER PRIMARY KEY,
            plan_id     INTEGER NOT NULL,
            event_date  TEXT NOT NULL,
            event_type  TEXT NOT NULL,
            shares      INTEGER NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );

        /* The following two tables are included purely as distractions */
        CREATE TABLE employees (
            emp_id     INTEGER PRIMARY KEY,
            name       TEXT,
            hire_date  TEXT
        );

        CREATE TABLE share_prices (
            id         INTEGER PRIMARY KEY,
            trade_date TEXT,
            ticker     TEXT,
            close_px   REAL
        );
        """
    )

    # ------------------------------------------------------------------
    # Insert plan master data
    # ------------------------------------------------------------------
    plans = [
        (RS_PLAN_CODE, RS_PLAN_NAME, "2004-01-01"),
        (ESP_PLAN_CODE, ESP_PLAN_NAME, "1999-05-15"),
        (PS_PLAN_CODE, PS_PLAN_NAME, "1987-07-01"),
    ]
    cur.executemany(
        "INSERT INTO plans (plan_code, name, inception_date) VALUES (?,?,?);",
        plans,
    )

    # Fetch generated IDs for convenience
    cur.execute("SELECT plan_code, plan_id FROM plans;")
    plan_id_map = {row[0]: row[1] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert reservation balances (multiple dates for noise)
    # ------------------------------------------------------------------
    reservations = [
        # Restricted Stock Plan
        (plan_id_map[RS_PLAN_CODE], "2005-12-31", 700_000),
        (plan_id_map[RS_PLAN_CODE], "2006-12-31", RS_RESERVED_2006),
        # ESP – distractor
        (plan_id_map[ESP_PLAN_CODE], "2006-12-31", ESP_RESERVED_2006),
        # PSP – distractor
        (plan_id_map[PS_PLAN_CODE], "2006-12-31", PS_RESERVED_2006),
    ]
    cur.executemany(
        "INSERT INTO plan_reservations (plan_id, reservation_date, shares_reserved) VALUES (?,?,?);",
        reservations,
    )

    # ------------------------------------------------------------------
    # Insert equity events for the Restricted Stock plan only.  These rows
    # allow derivation of the 16 291 non-vested balance *without* storing it
    # directly.
    # ------------------------------------------------------------------
    rs_events = [
        (plan_id_map[RS_PLAN_CODE], "2005-12-31", "opening_balance", RS_OPENING_BALANCE_2005),
        (plan_id_map[RS_PLAN_CODE], "2006-02-01", "grant",            RS_2006_GRANT),
        (plan_id_map[RS_PLAN_CODE], "2006-12-20", "forfeit",          RS_2006_FORFEIT),
        (plan_id_map[RS_PLAN_CODE], "2006-12-30", "vest",             RS_2006_VEST),
    ]
    cur.executemany(
        "INSERT INTO equity_events (plan_id, event_date, event_type, shares) VALUES (?,?,?,?);",
        rs_events,
    )

    # Additional noisy events for other plans --------------------------------
    noise_events = [
        (plan_id_map[ESP_PLAN_CODE], "2006-03-31", "purchase", 165_306),
        (plan_id_map[PS_PLAN_CODE],  "2006-04-15", "match",    204_000),
    ]
    cur.executemany(
        "INSERT INTO equity_events (plan_id, event_date, event_type, shares) VALUES (?,?,?,?);",
        noise_events,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point ------------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Augmented synthetic DB generator for finance QA environment")
    parser.add_argument("--output", default=DEFAULT_DB, help="Path to the SQLite DB to create")
    args = parser.parse_args()

    build_db(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()