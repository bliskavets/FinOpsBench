import argparse
import random
import sqlite3
from pathlib import Path


######################################################################
#  Synthetic Database Generator – Augmented Version                  #
######################################################################
#  The purpose of this script is to create a *richer* SQLite schema  #
#  that still contains the information required to answer the target #
#  question, but also introduces a significant amount of additional  #
#  (irrelevant) data intended to distract naïve agents.              #
######################################################################


def create_schema(cur: sqlite3.Cursor):
    """Create all tables for the augmented environment."""

    # Dimensional tables -------------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS plans (
            plan_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_name   TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            year_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            year_number INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_quarters (
            quarter_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            quarter_num  INTEGER NOT NULL CHECK (quarter_num BETWEEN 1 AND 4)
        );
        """
    )

    # Fact table containing grant information ---------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS grants (
            grant_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            plan_id       INTEGER NOT NULL,
            year_id       INTEGER NOT NULL,
            quarter_id    INTEGER NOT NULL,
            units_granted INTEGER NOT NULL,
            FOREIGN KEY(plan_id)    REFERENCES plans(plan_id),
            FOREIGN KEY(year_id)    REFERENCES fiscal_years(year_id),
            FOREIGN KEY(quarter_id) REFERENCES fiscal_quarters(quarter_id)
        );
        """
    )

    # Additional noisy tables -------------------------------------------
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_repurchases (
            repurchase_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id         INTEGER NOT NULL,
            shares_bought   INTEGER NOT NULL,
            avg_price       REAL NOT NULL,
            FOREIGN KEY(year_id) REFERENCES fiscal_years(year_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS employee_stock_purchase_plan (
            esp_id           INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id      INTEGER NOT NULL,
            year_id          INTEGER NOT NULL,
            shares_purchased INTEGER NOT NULL,
            FOREIGN KEY(year_id) REFERENCES fiscal_years(year_id)
        );
        """
    )


def populate_dimension_tables(cur: sqlite3.Cursor):
    """Populate dimension tables with deterministic values."""

    # Plans -------------------------------------------------------------
    plans = [
        ("Long-Term Incentive Plan",),
        ("Short-Term Cash Bonus Plan",),
        ("Executive Stock Option Plan",),
    ]
    cur.executemany("INSERT OR IGNORE INTO plans (plan_name) VALUES (?);", plans)

    # Fiscal years (2008-2018 gives plenty of noise) -------------------
    years = [(yr,) for yr in range(2008, 2019)]
    cur.executemany("INSERT OR IGNORE INTO fiscal_years (year_number) VALUES (?);", years)

    # Fiscal quarters ---------------------------------------------------
    quarters = [(q,) for q in range(1, 5)]
    cur.executemany("INSERT OR IGNORE INTO fiscal_quarters (quarter_num) VALUES (?);", quarters)


def get_id(cur: sqlite3.Cursor, table: str, column: str, value):
    """Utility to fetch the primary key id from *table* where *column* = *value*."""
    cur.execute(f"SELECT {table[:-1]}_id FROM {table} WHERE {column} = ?;", (value,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Value '{value}' not found in table '{table}'.")
    return row[0]


def populate_grants(cur: sqlite3.Cursor):
    """Populate the *grants* table with both relevant and irrelevant data."""

    # Fetch IDs for dimension look-ups
    lti_plan_id = get_id(cur, "plans", "plan_name", "Long-Term Incentive Plan")

    # Map year -> year_id for convenience
    cur.execute("SELECT year_number, year_id FROM fiscal_years;")
    year_map = {row[0]: row[1] for row in cur.fetchall()}

    # Map quarter -> quarter_id
    cur.execute("SELECT quarter_num, quarter_id FROM fiscal_quarters;")
    q_map = {row[0]: row[1] for row in cur.fetchall()}

    # 1. Insert the *correct* rows for the question --------------------
    correct_rows = [
        # year, qtr, units
        (2012, 1, 100_000),
        (2011, 1, 92_500),
        (2010, 1, 80_500),
    ]
    grant_rows = [
        (
            lti_plan_id,
            year_map[yr],
            q_map[qtr],
            units,
        )
        for yr, qtr, units in correct_rows
    ]

    # 2. Create *distractor* rows for other quarters / years ----------
    random.seed(42)  # deterministic noise
    for yr in range(2008, 2019):
        for qtr in range(1, 5):
            # Skip the three rows we already have (they will be re-inserted below)
            if (yr, qtr) in [(r[0], r[1]) for r in correct_rows]:
                continue
            # Generate random units between 50k and 140k
            units = random.randint(50_000, 140_000)
            grant_rows.append(
                (
                    lti_plan_id,
                    year_map[yr],
                    q_map[qtr],
                    units,
                )
            )

    # 3. Add additional noise for other *plans* -----------------------
    cur.execute("SELECT plan_id FROM plans WHERE plan_name <> 'Long-Term Incentive Plan';")
    other_plan_ids = [row[0] for row in cur.fetchall()]
    for plan_id in other_plan_ids:
        for yr in range(2008, 2019):
            for qtr in range(1, 5):
                units = random.randint(10_000, 80_000)
                grant_rows.append((plan_id, year_map[yr], q_map[qtr], units))

    # Bulk insert all generated rows
    cur.executemany(
        """
        INSERT INTO grants (plan_id, year_id, quarter_id, units_granted)
        VALUES (?, ?, ?, ?);
        """,
        grant_rows,
    )


def populate_noise_tables(cur: sqlite3.Cursor):
    """Fill the distraction tables with synthetic but irrelevant data."""

    # Helper map for years
    cur.execute("SELECT year_id FROM fiscal_years;")
    year_ids = [row[0] for row in cur.fetchall()]

    random.seed(99)

    # stock_repurchases --------------------------------------------------
    repurchase_rows = [
        (
            year_id,
            random.randint(50_000, 2_000_000),  # shares
            round(random.uniform(20.0, 120.0), 2),  # avg price
        )
        for year_id in year_ids
    ]
    cur.executemany(
        """
        INSERT INTO stock_repurchases (year_id, shares_bought, avg_price)
        VALUES (?, ?, ?);
        """,
        repurchase_rows,
    )

    # employee_stock_purchase_plan -------------------------------------
    esp_rows = []
    for employee_id in range(1, 501):  # 500 synthetic employees
        for year_id in year_ids:
            shares = random.randint(0, 3_840)  # Max per plan rules
            esp_rows.append((employee_id, year_id, shares))
    cur.executemany(
        """
        INSERT INTO employee_stock_purchase_plan (employee_id, year_id, shares_purchased)
        VALUES (?, ?, ?);
        """,
        esp_rows,
    )


def create_database(db_path: Path):
    """Main orchestration function."""
    # Remove existing DB if present to guarantee idempotency
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_dimension_tables(cur)
    populate_grants(cur)
    populate_noise_tables(cur)

    conn.commit()
    conn.close()


######################################################################
#                           Entrypoint                               #
######################################################################


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    # Ensure parent directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    create_database(db_path)


if __name__ == "__main__":
    main()
