import argparse
import sqlite3
import random
from pathlib import Path
from datetime import datetime


def create_schema(conn: sqlite3.Connection):
    """Create a richer schema than the minimal version, splitting the data
    across multiple related tables.  The goal is to force multi-hop queries
    (joins) to retrieve the final answer.
    """

    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS plans (
            plan_id     INTEGER PRIMARY KEY,
            name        TEXT NOT NULL UNIQUE,
            category    TEXT
        );

        CREATE TABLE IF NOT EXISTS issuance_events (
            issuance_id INTEGER PRIMARY KEY,
            plan_id     INTEGER NOT NULL,
            event_date  TEXT NOT NULL,          -- ISO date string
            shares_issued INTEGER NOT NULL,
            notes       TEXT,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );

        -- We purposefully separate price information so an agent must JOIN to
        -- obtain both shares and price.
        CREATE TABLE IF NOT EXISTS issuance_prices (
            price_id     INTEGER PRIMARY KEY,
            issuance_id  INTEGER NOT NULL,
            price_type   TEXT NOT NULL,          -- e.g. 'weighted_avg', 'closing_price'
            price        REAL NOT NULL,          -- USD per share
            FOREIGN KEY (issuance_id) REFERENCES issuance_events(issuance_id)
        );

        -- Add a redundant summary table to increase the temptation of wrong
        -- shortcuts.  We do NOT store the key 2016 Employee Stock Purchase Plan
        -- row here so an agent relying solely on this table will fail.
        CREATE TABLE IF NOT EXISTS yearly_summary (
            summary_id INTEGER PRIMARY KEY,
            year        INTEGER NOT NULL,
            plan_id     INTEGER NOT NULL,
            total_shares INTEGER NOT NULL,
            est_cash_millions REAL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Synthetic data helpers
# ---------------------------------------------------------------------------

EMPLOYEE_STOCK_PURCHASE_SHARES_2016 = 165_306
EMPLOYEE_STOCK_PURCHASE_PRICE_2016 = 27.36  # weighted-average price USD


def seed_data(conn: sqlite3.Connection, seed: int = 42):
    """Populate the augmented schema with synthetic but plausible data."""
    random.seed(seed)

    # 1) Insert plan master data
    plans = [
        (1, "Employee Stock Purchase Plan", "Employee Benefit"),
        (2, "Executive Compensation Plan", "Executive Incentive"),
        (3, "Profit Sharing Plan", "Employee Benefit"),
        (4, "Dividend Reinvestment Plan", "Shareholder Program"),
        (5, "Secondary Offering", "Capital Markets"),
    ]
    conn.executemany("INSERT OR IGNORE INTO plans (plan_id, name, category) VALUES (?, ?, ?);", plans)

    # 2) Insert a variety of issuance events spanning years 2013-2018
    issuance_rows = []
    price_rows = []
    issuance_id_counter = 100  # start id for readability

    for year in range(2013, 2019):
        for plan_id in range(1, 6):
            # Randomly decide how many issuance events for this plan/year
            num_events = random.randint(0, 3)
            for _ in range(num_events):
                issuance_id_counter += 1
                # Random event date within the year
                month = random.randint(1, 12)
                day = random.randint(1, 28)  # avoid month-end complications
                event_date = datetime(year, month, day).strftime("%Y-%m-%d")

                # Determine shares issued
                if year == 2016 and plan_id == 1 and num_events == 0:  # safeguard, but unlikely path
                    shares = EMPLOYEE_STOCK_PURCHASE_SHARES_2016
                else:
                    shares = random.randint(5_000, 300_000)

                # Add deliberate distractor: huge secondary offering in 2016
                if year == 2016 and plan_id == 5 and _ == 0:
                    shares = 10_000_000  # big number to tempt the unwary

                issuance_rows.append(
                    (issuance_id_counter, plan_id, event_date, shares, None)
                )

                # Price entries: always at least a closing price
                closing_price = round(random.uniform(15.0, 60.0), 2)
                price_rows.append(
                    (None, issuance_id_counter, "closing_price", closing_price)
                )

                # Occasionally include a weighted average price (needed for cash calc)
                if random.random() < 0.4:
                    wap = round(closing_price * random.uniform(0.95, 1.05), 2)
                    price_rows.append(
                        (None, issuance_id_counter, "weighted_avg", wap)
                    )

    # 3) Ensure the critical issuance event for 2016 Employee Stock Purchase Plan
    issuance_id_counter += 1
    critical_issuance_id = issuance_id_counter
    issuance_rows.append(
        (
            critical_issuance_id,
            1,  # plan_id for Employee Stock Purchase Plan
            "2016-12-31",
            EMPLOYEE_STOCK_PURCHASE_SHARES_2016,
            "Year-end ESPP purchase"
        )
    )
    # Insert two prices for this event: one closing (noise) and one weighted average (truth)
    price_rows.extend(
        [
            (None, critical_issuance_id, "closing_price", 28.10),
            (None, critical_issuance_id, "weighted_avg", EMPLOYEE_STOCK_PURCHASE_PRICE_2016),
        ]
    )

    # Bulk insert
    conn.executemany(
        """
        INSERT INTO issuance_events (issuance_id, plan_id, event_date, shares_issued, notes)
        VALUES (?, ?, ?, ?, ?);
        """,
        issuance_rows,
    )

    conn.executemany(
        """
        INSERT INTO issuance_prices (price_id, issuance_id, price_type, price)
        VALUES (?, ?, ?, ?);
        """,
        price_rows,
    )

    # 4) Fill yearly_summary with misleading data (exclude ESPP 2016 entry)
    summary_rows = []
    for year in range(2013, 2019):
        for plan_id in (2, 3, 4, 5):  # skip plan 1 deliberately
            total_shares = random.randint(50_000, 500_000)
            est_cash = round(total_shares * random.uniform(20, 40) / 1_000_000, 1)
            summary_rows.append((None, year, plan_id, total_shares, est_cash))
    conn.executemany(
        """
        INSERT INTO yearly_summary (summary_id, year, plan_id, total_shares, est_cash_millions)
        VALUES (?, ?, ?, ?, ?);
        """,
        summary_rows,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent:
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path))
    try:
        create_schema(conn)
        seed_data(conn)
        print(f"Augmented synthetic finance database created at {db_path.resolve()}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
