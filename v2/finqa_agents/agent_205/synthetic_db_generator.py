import argparse
import sqlite3
import random
import datetime

"""
This generator builds a tiny synthetic SQLite database that holds the data needed
for the question plus plenty of distracting/irrelevant data so that an agent will
have to call the correct tool(s) instead of simply reading the first record of a
single‐row table.

Schema overview
===============
1. vested_awards  – core table with the total fair value of restricted stock and
                   performance awards vested, expressed in millions of USD.
                   • year_label TEXT   – label of the fiscal period (e.g. "2017" or
                                         "2016_transition")
                   • period_end DATE  – closing date of that fiscal period
                   • fair_value REAL  – dollar amount in millions
                   • source TEXT      – free-text provenance / memo field

2. noise_transactions – a red-herring table containing thousands of fake cash
                        transactions that are **not** needed for the task but
                        will remain in the database to increase its size and
                        complexity.

Only the vested_awards table is actually useful for answering the question, but
nothing in the environment explicitly tells the agent that.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Core table with the information we require
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS vested_awards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_label TEXT NOT NULL,
            period_end DATE NOT NULL,
            fair_value REAL NOT NULL, -- in millions of USD
            source TEXT
        );
        """
    )

    # A noisy, irrelevant table to make the DB less trivial
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS noise_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            txn_date DATE,
            amount REAL,
            counterparty TEXT,
            description TEXT
        );
        """
    )
    conn.commit()


def populate_core_data(conn: sqlite3.Connection):
    """Insert the exact figures required for the task along with some extra years."""
    core_rows = [
        ("2014", "2014-05-31", 22.72, "Synthetic 10-K"),
        ("2015", "2015-05-31", 15.00, "Synthetic 10-K"),
        ("2016", "2016-05-31", 17.40, "Synthetic 10-K"),  # May fiscal year-end
        ("2016_transition", "2016-12-31", 20.00, "Synthetic 10-K"),
        ("2017", "2017-12-31", 33.70, "Synthetic 10-K"),
    ]
    conn.executemany(
        "INSERT INTO vested_awards (year_label, period_end, fair_value, source) VALUES (?,?,?,?);",
        core_rows,
    )
    conn.commit()


def populate_noise(conn: sqlite3.Connection, n_rows: int = 5000):
    """Generate a pile of random, financially‐looking but useless transactions."""
    cur = conn.cursor()
    start_date = datetime.date(2013, 1, 1)
    for _ in range(n_rows):
        delta_days = random.randint(0, 365 * 8)  # up to ~8 years of random dates
        txn_date = start_date + datetime.timedelta(days=delta_days)
        amount = round(random.uniform(-10_000_000, 10_000_000), 2)
        counterparty = random.choice([
            "ACME Corp.", "Foobar LLC", "Globex", "Initech", "Umbrella Co.", "Soylent" 
        ])
        description = random.choice([
            "Intercompany settlement", "Consulting fees", "Equipment purchase",
            "FX hedge", "Royalty payment", "Insurance premium"
        ])
        cur.execute(
            "INSERT INTO noise_transactions (txn_date, amount, counterparty, description) VALUES (?,?,?,?);",
            (txn_date.isoformat(), amount, counterparty, description),
        )
    conn.commit()


def build_database(db_path: str):
    conn = sqlite3.connect(db_path)
    create_schema(conn)
    populate_core_data(conn)
    populate_noise(conn, n_rows=5000)
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Where to save the sqlite database")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
