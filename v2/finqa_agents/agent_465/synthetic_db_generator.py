import argparse
import sqlite3
from pathlib import Path


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Drop tables if they exist (makes the generator idempotent when re-run)
    cur.executescript(
        """
        DROP TABLE IF EXISTS benefit_payments;
        DROP TABLE IF EXISTS plan_types;
        """
    )

    cur.executescript(
        """
        CREATE TABLE plan_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE benefit_payments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id     INTEGER NOT NULL,
            year_label  TEXT    NOT NULL,  -- could be a single year like "2018" or a range like "2023_2027"
            amount      REAL    NOT NULL,  -- stored in millions as in the narrative
            FOREIGN KEY (plan_id) REFERENCES plan_types(id)
        );

        CREATE INDEX idx_benefit_payments_plan_year ON benefit_payments(plan_id, year_label);
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert plan types
    plans = [
        "qualified defined benefit pension plans",
        "retiree medical and life insurance plans",
    ]
    cur.executemany("INSERT INTO plan_types(name) VALUES (?)", [(p,) for p in plans])

    # Helper: map plan name -> id
    cur.execute("SELECT id, name FROM plan_types")
    plan_id_map = {name: pid for pid, name in cur.fetchall()}

    # Insert benefit payment amounts (all amounts are in millions, per the scenario)
    pension_payments = [
        ("2018", 2450),
        ("2019", 2480),
        ("2020", 2560),
        ("2021", 2630),
        ("2022", 2700),
        ("2023_2027", 14200),  # aggregated amount for the period after 2023
    ]
    retiree_payments = [
        ("2018", 180),
        ("2019", 180),
        ("2020", 180),
        ("2021", 180),
        ("2022", 180),
        ("2023_2027", 820),
    ]

    def insert_rows(plan_name, rows):
        pid = plan_id_map[plan_name]
        cur.executemany(
            "INSERT INTO benefit_payments(plan_id, year_label, amount) VALUES (?, ?, ?)",
            [(pid, yl, amt) for yl, amt in rows],
        )

    insert_rows("qualified defined benefit pension plans", pension_payments)
    insert_rows("retiree medical and life insurance plans", retiree_payments)

    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic finance DB for benefit payments scenario.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path to output SQLite database file.")
    args = parser.parse_args()

    # Ensure parent directory exists
    db_path = Path(args.output)
    if not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
