import argparse
import os
import sqlite3
import random
from datetime import date, timedelta

"""synthetic_db_generator_augmented.py
Creates a richer, multi-table SQLite database for the ECP & AIS acquisition
scenario.  In addition to the minimal information required to compute the
immediate-cash / total-consideration percentage, we add extra transactions,
extra component types, and a payments schedule that can act as potential
"distractors" for an autonomous agent.

Schema (high-level):
    transactions               – one row per M&A deal
    consideration_components   – monetary components that sum to total
    transaction_parties        – buyers / sellers / advisors (noise)
    payments_schedule          – individual cash flows (finer granularity)

Only the first two tables are actually needed to solve the task, but the rest
help make the environment more realistic and harder to traverse.
"""

#######################################################################
# ---------------------------  SCHEMA  ------------------------------ #
#######################################################################

CREATE_TABLE_TRANSACTIONS = """
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    acquisition_year INTEGER NOT NULL,
    status TEXT DEFAULT 'closed'
);
"""

CREATE_TABLE_COMPONENTS = """
CREATE TABLE IF NOT EXISTS consideration_components (
    id INTEGER PRIMARY KEY,
    transaction_id INTEGER NOT NULL,
    component_type TEXT NOT NULL,        -- e.g. cash, contingent, stock, debt
    component_subtype TEXT,              -- free text (splits for extra hops)
    payment_timing TEXT,                 -- immediate, deferred, contingent
    amount_thousands INTEGER NOT NULL,   -- stored in thousands USD
    FOREIGN KEY (transaction_id) REFERENCES transactions(id)
);
"""

CREATE_TABLE_PARTIES = """
CREATE TABLE IF NOT EXISTS transaction_parties (
    id INTEGER PRIMARY KEY,
    transaction_id INTEGER NOT NULL,
    party_name TEXT NOT NULL,
    role TEXT CHECK( role IN ('buyer','seller','advisor','target') ) NOT NULL,
    FOREIGN KEY (transaction_id) REFERENCES transactions(id)
);
"""

CREATE_TABLE_PAYMENTS = """
CREATE TABLE IF NOT EXISTS payments_schedule (
    id INTEGER PRIMARY KEY,
    component_id INTEGER NOT NULL,
    due_date TEXT NOT NULL,              -- ISO date string
    amount_thousands INTEGER NOT NULL,
    paid_flag INTEGER DEFAULT 0,         -- 0 = unpaid, 1 = paid
    FOREIGN KEY (component_id) REFERENCES consideration_components(id)
);
"""

#######################################################################
# -----------------------  DATA GENERATION  ------------------------- #
#######################################################################

def insert_ecp_ais(conn: sqlite3.Connection):
    """Insert the *correct* transaction that the question is about."""
    cur = conn.cursor()

    # 1) Insert transaction row
    cur.execute(
        "INSERT INTO transactions (name, acquisition_year, status) VALUES (?,?,?);",
        ("ECP & AIS Combination", 2014, "closed"),
    )
    tx_id = cur.lastrowid

    # 2) Insert consideration components – we purposefully split the cash into
    #     two sub-components so that an agent needs to aggregate them.
    components = [
        # (component_type, component_subtype, payment_timing, amount_thousands)
        ("cash", "ais_initial_cash", "immediate", 2800),   # cash paid for AIS
        ("cash", "ecp_initial_cash", "immediate", 12950),  # cash paid for ECP
        ("contingent", "milestone_payout", "contingent", 6000),
    ]
    for ct, sub, timing, amt in components:
        cur.execute(
            """
            INSERT INTO consideration_components
                  (transaction_id, component_type, component_subtype, payment_timing, amount_thousands)
            VALUES (?,?,?,?,?);
            """,
            (tx_id, ct, sub, timing, amt),
        )
        comp_id = cur.lastrowid

        # For added indirection create at least one payment schedule row for each
        # component (immediate components have a single paid entry).
        due = date(2014, 7, 1)
        cur.execute(
            """
            INSERT INTO payments_schedule (component_id, due_date, amount_thousands, paid_flag)
            VALUES (?,?,?,1);
            """,
            (comp_id, due.isoformat(), amt),
        )

    # 3) Parties (pure noise – not required for the answer)
    parties = [
        ("Abiomed Europe", "buyer"),
        ("ECP GmbH", "target"),
        ("Aachen Innovative Solutions", "target"),
        ("SysCore AG", "seller"),
        ("Rothschild & Co", "advisor"),
    ]
    for name, role in parties:
        cur.execute(
            "INSERT INTO transaction_parties (transaction_id, party_name, role) VALUES (?,?,?);",
            (tx_id, name, role),
        )

    conn.commit()


def insert_decoy_transactions(conn: sqlite3.Connection, num: int = 5):
    """Insert a configurable number of additional random transactions to act as noise."""
    cur = conn.cursor()
    random.seed(42)
    for i in range(num):
        year = random.randint(2010, 2020)
        name = f"DecoyDeal_{year}_{i}"
        cur.execute(
            "INSERT INTO transactions (name, acquisition_year, status) VALUES (?,?,?);",
            (name, year, random.choice(["closed", "pending", "terminated"])),
        )
        tx_id = cur.lastrowid

        # Insert 1-4 random consideration components per decoy
        for _ in range(random.randint(1, 4)):
            comp_type = random.choice(["cash", "contingent", "stock", "debt"])
            timing = random.choice(["immediate", "deferred", "contingent"])
            amt = random.randint(500, 75000)
            cur.execute(
                """
                INSERT INTO consideration_components
                      (transaction_id, component_type, component_subtype, payment_timing, amount_thousands)
                VALUES (?,?,?,?,?);
                """,
                (
                    tx_id,
                    comp_type,
                    None,
                    timing,
                    amt,
                ),
            )

        # Optionally add a couple of random parties (noise)
        for _ in range(random.randint(1, 3)):
            cur.execute(
                "INSERT INTO transaction_parties (transaction_id, party_name, role) VALUES (?,?,?);",
                (tx_id, f"RandomCorp_{random.randint(1,100)}", random.choice(["buyer", "seller", "advisor"]))
            )

    conn.commit()

#######################################################################
# -------------------------  ENTRYPOINT  ---------------------------- #
#######################################################################

def create_augmented_db(db_path: str):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path)

    # Create schema
    conn.execute("PRAGMA foreign_keys = 1;")
    for ddl in [CREATE_TABLE_TRANSACTIONS, CREATE_TABLE_COMPONENTS, CREATE_TABLE_PARTIES, CREATE_TABLE_PAYMENTS]:
        conn.execute(ddl)

    # Populate data
    insert_ecp_ais(conn)
    insert_decoy_transactions(conn, num=8)  # eight noisy deals should suffice

    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for the ECP & AIS scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to save the SQLite database")
    args = parser.parse_args()

    # If a prior DB exists from the non-augmented generator, replace it so that
    # we start from a known state.
    if os.path.isfile(args.output):
        os.remove(args.output)

    create_augmented_db(args.output)

if __name__ == "__main__":
    main()
