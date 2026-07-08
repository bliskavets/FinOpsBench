import argparse
import random
import sqlite3
from pathlib import Path

"""
Synthetic Database Generator (augmented version)
------------------------------------------------
This generator extends the minimal database that existed in the initial
solution into a **richer, more fragmented schema** so that the path from the
question to the answer requires more hops and, consequently, more tool calls.

Schema overview:

1. companies(id, name)
2. fiscal_years(id, year)
3. trading_statistics(id, company_id, year_id, total_trading_days)
4. gain_thresholds(id, threshold_millions)
5. gain_statistics(id, company_id, year_id, threshold_id, days_above_threshold)
6. (noise) departments(id, name)
7. (noise) daily_prices(id, company_id, date, open, close)

Only tables 1–5 are actually necessary for deriving the correct answer, but a
few distracting tables are added to complicate the search space for an agent.

The *essential* ground-truth data point we must embed is:
    • company  : "JPMorgan Chase & Co."
    • year     : 2012
    • threshold: 200 million USD
    • days_above_threshold: 8
    • total_trading_days : 261

All other data are randomly generated (yet plausible-looking) so that they do
NOT accidentally encode the answer and lure the agent away from the required
path.
"""

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop any pre-existing objects so that running the script twice is safe
    cur.executescript(
        """
        DROP TABLE IF EXISTS daily_prices;
        DROP TABLE IF EXISTS departments;
        DROP TABLE IF EXISTS gain_statistics;
        DROP TABLE IF EXISTS gain_thresholds;
        DROP TABLE IF EXISTS trading_statistics;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS companies;
        """
    )

    # Core dimension tables
    cur.execute(
        """CREATE TABLE companies(
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                name    TEXT UNIQUE NOT NULL
            )"""
    )

    cur.execute(
        """CREATE TABLE fiscal_years(
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER UNIQUE NOT NULL
            )"""
    )

    cur.execute(
        """CREATE TABLE gain_thresholds(
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                threshold_millions INTEGER NOT NULL UNIQUE
            )"""
    )

    # Fact tables
    cur.execute(
        """CREATE TABLE trading_statistics(
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id          INTEGER NOT NULL,
                year_id             INTEGER NOT NULL,
                total_trading_days  INTEGER NOT NULL,
                FOREIGN KEY(company_id) REFERENCES companies(id),
                FOREIGN KEY(year_id)    REFERENCES fiscal_years(id),
                UNIQUE(company_id, year_id)
            )"""
    )

    cur.execute(
        """CREATE TABLE gain_statistics(
                id                 INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id         INTEGER NOT NULL,
                year_id            INTEGER NOT NULL,
                threshold_id       INTEGER NOT NULL,
                days_above_threshold INTEGER NOT NULL,
                FOREIGN KEY(company_id)   REFERENCES companies(id),
                FOREIGN KEY(year_id)      REFERENCES fiscal_years(id),
                FOREIGN KEY(threshold_id) REFERENCES gain_thresholds(id),
                UNIQUE(company_id, year_id, threshold_id)
            )"""
    )

    # A couple of distraction tables ------------------------------
    cur.execute(
        """CREATE TABLE departments(
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            )"""
    )

    cur.execute(
        """CREATE TABLE daily_prices(
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id INTEGER NOT NULL,
                date       TEXT NOT NULL,
                open       REAL NOT NULL,
                close      REAL NOT NULL,
                FOREIGN KEY(company_id) REFERENCES companies(id)
            )"""
    )

    conn.commit()


def _get_id(cur: sqlite3.Cursor, table: str, column: str, value):
    cur.execute(f"SELECT id FROM {table} WHERE {column} = ?", (value,))
    row = cur.fetchone()
    return row[0] if row else None


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # -----------------------------
    # 1. Dimension: companies
    # -----------------------------
    companies = [
        "JPMorgan Chase & Co.",
        "Goldman Sachs Group Inc.",
        "Bank of America Corporation",
        "Citigroup Inc.",
    ]
    for comp in companies:
        cur.execute("INSERT INTO companies(name) VALUES (?)", (comp,))

    # -----------------------------
    # 2. Dimension: fiscal years
    # -----------------------------
    years = [2011, 2012, 2013]
    for yr in years:
        cur.execute("INSERT INTO fiscal_years(year) VALUES (?)", (yr,))

    # -----------------------------
    # 3. Dimension: gain thresholds
    # -----------------------------
    thresholds = [50, 100, 200, 300]  # amounts in millions USD
    for th in thresholds:
        cur.execute(
            "INSERT INTO gain_thresholds(threshold_millions) VALUES (?)", (th,)
        )

    conn.commit()

    # Convenience ID caches
    company_ids = {
        name: _get_id(cur, "companies", "name", name) for name in companies
    }
    year_ids = {yr: _get_id(cur, "fiscal_years", "year", yr) for yr in years}
    threshold_ids = {
        th: _get_id(cur, "gain_thresholds", "threshold_millions", th)
        for th in thresholds
    }

    # -----------------------------
    # 4. trading_statistics (one row per company/year)
    # -----------------------------
    rng = random.Random(42)
    for comp in companies:
        for yr in years:
            # Total trading days: choose 260-263; but for JPM-2012 hard-code 261
            if comp == "JPMorgan Chase & Co." and yr == 2012:
                total_days = 261
            else:
                total_days = rng.randint(260, 263)
            cur.execute(
                """INSERT INTO trading_statistics(company_id, year_id, total_trading_days)
                       VALUES (?, ?, ?)""",
                (company_ids[comp], year_ids[yr], total_days),
            )

    # -----------------------------
    # 5. gain_statistics (company/year/threshold)
    # -----------------------------
    for comp in companies:
        for yr in years:
            total_days = _get_total_days(cur, company_ids[comp], year_ids[yr])
            for th in thresholds:
                if (
                    comp == "JPMorgan Chase & Co."
                    and yr == 2012
                    and th == 200
                ):
                    days_above = 8  # THE crucial fact
                else:
                    # Generate a semi-realistic, strictly less than total_days value
                    base_ratio = rng.uniform(0.01, 0.10)  # 1%-10% days above threshold
                    # The higher the threshold, the fewer days – simple heuristic
                    adjusted_ratio = base_ratio * (200 / th)
                    days_above = max(0, round(total_days * adjusted_ratio))
                cur.execute(
                    """INSERT INTO gain_statistics(
                            company_id, year_id, threshold_id, days_above_threshold)
                           VALUES (?, ?, ?, ?)""",
                    (
                        company_ids[comp],
                        year_ids[yr],
                        threshold_ids[th],
                        days_above,
                    ),
                )

    # -----------------------------
    # 6. Noise tables population
    # -----------------------------
    departments = ["CIB", "Asset Management", "Consumer Banking", "Treasury"]
    for dept in departments:
        cur.execute("INSERT INTO departments(name) VALUES (?)", (dept,))

    # Generate a handful of daily prices for distraction
    for comp in companies:
        for i in range(5):  # 5 random dates
            date = f"2012-01-{10+i:02d}"
            price_open = round(rng.uniform(20, 60), 2)
            price_close = round(price_open + rng.uniform(-1, 1), 2)
            cur.execute(
                """INSERT INTO daily_prices(company_id, date, open, close)
                       VALUES (?, ?, ?, ?)""",
                (company_ids[comp], date, price_open, price_close),
            )

    conn.commit()


def _get_total_days(cur: sqlite3.Cursor, company_id: int, year_id: int) -> int:
    cur.execute(
        """SELECT total_trading_days FROM trading_statistics
           WHERE company_id = ? AND year_id = ?""",
        (company_id, year_id),
    )
    row = cur.fetchone()
    return int(row[0])


def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB with extra complexity"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite DB output path (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent and not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
