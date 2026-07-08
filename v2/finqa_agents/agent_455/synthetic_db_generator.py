import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic DB Generator for the salary-difference scenario
# ---------------------------------------------------------------------------
# This script creates a tiny SQLite database that contains exactly the data
# required to answer the question: "what is the difference between the highest
# and the second highest base salary?"  
# ---------------------------------------------------------------------------

DATA = [
    {
        "name": "a . christopher bakken iii",
        "base_salary": 620125,
        "target_pct": 70,
        "payout_pct": 129,
        "incentive_award": 559973,
    },
    {
        "name": "marcus v . brown",
        "base_salary": 630000,
        "target_pct": 70,
        "payout_pct": 129,
        "incentive_award": 568890,
    },
    {
        "name": "leo p . denault",
        "base_salary": 1230000,
        "target_pct": 135,
        "payout_pct": 129,
        "incentive_award": 2142045,
    },
    {
        "name": "haley r . fisackerly",
        "base_salary": 355300,
        "target_pct": 40,
        "payout_pct": 119,
        "incentive_award": 169123,
    },
    {
        "name": "andrew s . marsh",
        "base_salary": 600000,
        "target_pct": 70,
        "payout_pct": 129,
        "incentive_award": 541800,
    },
    {
        "name": "phillip r . may jr .",
        "base_salary": 366150,
        "target_pct": 60,
        "payout_pct": 137,
        "incentive_award": 300000,
    },
    {
        "name": "sallie t . rainer",
        "base_salary": 328275,
        "target_pct": 40,
        "payout_pct": 119,
        "incentive_award": 156259,
    },
    {
        "name": "charles l . rice jr .",
        "base_salary": 286424,
        "target_pct": 40,
        "payout_pct": 79,
        "incentive_award": 91000,
    },
    {
        "name": "richard c . riley",
        "base_salary": 344200,
        "target_pct": 40,
        "payout_pct": 204,
        "incentive_award": 280661,
    },
    {
        "name": "roderick k . west",
        "base_salary": 675598,
        "target_pct": 70,
        "payout_pct": 129,
        "incentive_award": 610065,
    },
]


def create_tables(conn: sqlite3.Connection):
    """Create the schema needed for this scenario."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS executive_compensation (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL,
            base_salary     INTEGER NOT NULL,   -- store as pure integer dollars
            target_pct      REAL,
            payout_pct      REAL,
            incentive_award INTEGER
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    """Insert the hard-coded synthetic rows into the DB."""
    insert_sql = (
        "INSERT INTO executive_compensation (name, base_salary, target_pct, payout_pct, incentive_award)\n"
        "VALUES (:name, :base_salary, :target_pct, :payout_pct, :incentive_award)"
    )
    with conn:
        conn.executemany(insert_sql, DATA)


def generate_db(path: str):
    conn = sqlite3.connect(path)
    create_tables(conn)
    populate_data(conn)
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic SQLite DB for the finance Q&A task.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite file that will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    generate_db(args.output)
    print(f"Synthetic database created at {args.output}")


if __name__ == "__main__":
    main()
