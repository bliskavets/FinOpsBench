import argparse
import os
import sqlite3

"""
Synthetic Database Generator (Augmented Version)
------------------------------------------------
This script builds a *richer* synthetic SQLite database that captures the data
necessary to compute the portion of securities already issued for **equity
compensation plans that have been approved by security-holders**.  

Compared with the minimal version, the information is now scattered across
multiple related tables and inter-mixed with distracting, irrelevant rows so
that an agent must follow a multi-hop reasoning chain (join tables, filter for
approved plans, aggregate figures, etc.).  The correct answer remains 39.9 %.

Database schema (overview)
--------------------------
1. plans
   • plan_id INTEGER PRIMARY KEY
   • name TEXT – human-readable name of the plan
   • approved INTEGER – 1 if approved by security-holders, 0 otherwise

2. plan_issuances   – cumulative securities ALREADY issued (a.k.a. outstanding)
   • plan_id  INTEGER FK → plans.plan_id
   • issued   INTEGER  – number of issued/outstanding securities

3. plan_authorisations – securities still authorised but NOT issued
   • plan_id   INTEGER FK → plans.plan_id
   • remaining INTEGER  – number of remaining authorised securities

4. plan_exercise_prices – *noise* column not needed for the task
   • plan_id INTEGER FK → plans.plan_id
   • weighted_avg_ex_price REAL

5. historic_issuance_log – completely irrelevant distraction table
   • log_id INTEGER PRIMARY KEY
   • plan_id INTEGER
   • tx_date TEXT
   • qty INTEGER

Only the first three tables are required to compute the answer, but the others
exist to increase schema complexity.
"""

# ---------------------------------------------------------------------------
# Schema helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plans (
            plan_id   INTEGER PRIMARY KEY,
            name      TEXT NOT NULL,
            approved  INTEGER NOT NULL CHECK (approved IN (0,1))
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plan_issuances (
            plan_id INTEGER NOT NULL,
            issued  INTEGER NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plan_authorisations (
            plan_id   INTEGER NOT NULL,
            remaining INTEGER NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """
    )

    # Extra tables that add noise / complexity
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plan_exercise_prices (
            plan_id INTEGER NOT NULL,
            weighted_avg_ex_price REAL NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS historic_issuance_log (
            log_id  INTEGER PRIMARY KEY,
            plan_id INTEGER,
            tx_date TEXT,
            qty     INTEGER,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

APPROVED_PLANS = [
    # (name, issued, remaining, weighted_avg_price)
    (
        "Amended & Restated 2000 Long-Term Incentive Plan",
        1_200_000,
        2_300_000,
        24.8,
    ),
    (
        "Amended & Restated 2005 Incentive Plan",
        2_000_000,
        3_000_000,
        25.2,
    ),
    (
        "Non-Employee Director Stock Option Plan",
        1_471_000,
        2_079_000,
        26.1,
    ),
    ("Employee Stock Purchase Plan", 500_000, 400_000, 23.9),
]

UNAPPROVED_PLANS = [
    # Completely fictional unapproved plans to distract the agent
    ("2012 Phantom Equity Appreciation Plan", 15_000, 35_000, 10.0),
    ("2020 Executive Performance Share Plan", 2_014, 2_014, 12.5),
]


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert approved plans first
    for idx, (name, issued, remaining, price) in enumerate(APPROVED_PLANS, start=1):
        cur.execute("INSERT INTO plans (plan_id, name, approved) VALUES (?,?,1);", (idx, name))
        cur.execute(
            "INSERT INTO plan_issuances (plan_id, issued) VALUES (?,?);",
            (idx, issued),
        )
        cur.execute(
            "INSERT INTO plan_authorisations (plan_id, remaining) VALUES (?,?);",
            (idx, remaining),
        )
        cur.execute(
            "INSERT INTO plan_exercise_prices (plan_id, weighted_avg_ex_price) VALUES (?,?);",
            (idx, price),
        )

    # Continue primary key numbering for unapproved plans
    pk_base = len(APPROVED_PLANS) + 1
    for offset, (name, issued, remaining, price) in enumerate(UNAPPROVED_PLANS):
        plan_id = pk_base + offset
        cur.execute("INSERT INTO plans (plan_id, name, approved) VALUES (?,?,0);", (plan_id, name))
        cur.execute(
            "INSERT INTO plan_issuances (plan_id, issued) VALUES (?,?);",
            (plan_id, issued),
        )
        cur.execute(
            "INSERT INTO plan_authorisations (plan_id, remaining) VALUES (?,?);",
            (plan_id, remaining),
        )
        cur.execute(
            "INSERT INTO plan_exercise_prices (plan_id, weighted_avg_ex_price) VALUES (?,?);",
            (plan_id, price),
        )

    # Populate the noisy historic_issuance_log table with dummy rows
    log_entries = []
    for plan_id in range(1, pk_base + len(UNAPPROVED_PLANS)):
        # create 3 dummy log rows per plan
        for i in range(3):
            qty = (i + 1) * 1000  # meaningless
            tx_date = f"202{ i }-0{ (i+1) }-15"
            log_entries.append((plan_id, tx_date, qty))
    cur.executemany(
        "INSERT INTO historic_issuance_log (plan_id, tx_date, qty) VALUES (?,?,?);",
        log_entries,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database with multi-table schema"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored",
    )
    args = parser.parse_args()

    # Always start from a clean slate for deterministic results
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
