import argparse
import sqlite3
import os
from datetime import date

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a more elaborate SQLite database to model dividend information for
multiple companies (including Republic Services, Inc.) and multiple dividend
"flavours" (cash / stock).  The schema is intentionally richer than necessary
for the target question so that an agent must correctly filter on *both*
company and dividend_type to obtain the right figures.

Schema overview:
1. companies(id, ticker, name)
2. dividend_payments(id, company_id, fiscal_year, dividend_type, amount_million)
3. dividend_announcements(id, company_id, announcement_date, dividend_per_share)

Only the first two tables are strictly required for computing annual cash
amounts, but a third table is added as potential distraction.
"""

# ---------------------------------------------------------------------------
# Helper / core generation logic
# ---------------------------------------------------------------------------

def generate_database(db_path: str):
    """Create (or recreate) the SQLite database at *db_path* and fill it with
    data for a handful of companies.  Dividend figures are in millions of USD.
    """
    # Ensure parent directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    # Re-create the DB from scratch if it already exists
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1. Schema creation
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        /* -------------------------------------------------------------- */
        /*  Table: companies                                              */
        /* -------------------------------------------------------------- */
        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker  TEXT UNIQUE NOT NULL,
            name    TEXT UNIQUE NOT NULL
        );

        /* -------------------------------------------------------------- */
        /*  Table: dividend_payments                                      */
        /* -------------------------------------------------------------- */
        /*  Stores *annual* dividend totals (in millions, already         */
        /*  aggregated).  dividend_type distinguishes between             */
        /*  'cash', 'stock', etc.                                         */
        CREATE TABLE dividend_payments (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            dividend_type   TEXT CHECK(dividend_type IN ('cash','stock','special')),
            amount_million  REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );

        /* -------------------------------------------------------------- */
        /*  Table: dividend_announcements (noise / distraction)           */
        /* -------------------------------------------------------------- */
        /*  Holds per-announcement details which are *not* required for   */
        /*  the main question.                                            */
        CREATE TABLE dividend_announcements (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id          INTEGER NOT NULL,
            announcement_date   DATE NOT NULL,
            dividend_per_share  REAL NOT NULL,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Seed data                                                       
    # ------------------------------------------------------------------

    # 2.1 Companies -----------------------------------------------------
    companies = [
        ("RSG", "Republic Services, Inc."),
        ("WM",  "Waste Management, Inc."),
        ("SRCL", "Stericycle, Inc."),
        ("CLH", "Clean Harbors, Inc.")
    ]
    cur.executemany("INSERT INTO companies(ticker, name) VALUES(?, ?);", companies)

    # Fetch generated IDs for later reference
    cur.execute("SELECT ticker, id FROM companies;")
    ticker_to_id = {ticker: cid for ticker, cid in cur.fetchall()}

    # 2.2 Dividend payments -------------------------------------------
    # Data of interest: Republic Services – cash dividends for 2016-2018
    dividend_rows = [
        # Republic – cash
        (ticker_to_id["RSG"], 2016, "cash", 423.8),
        (ticker_to_id["RSG"], 2017, "cash", 446.3),
        (ticker_to_id["RSG"], 2018, "cash", 468.4),
        # Republic – stock (noise)
        (ticker_to_id["RSG"], 2017, "stock", 50.0),
        # Other companies – cash (noise)
        (ticker_to_id["WM"], 2016, "cash", 700.2),
        (ticker_to_id["WM"], 2017, "cash", 730.1),
        (ticker_to_id["WM"], 2018, "cash", 760.0),
        (ticker_to_id["SRCL"], 2018, "cash", 120.5),
        # Special dividends for other companies (more noise)
        (ticker_to_id["CLH"], 2017, "special", 200.0)
    ]

    cur.executemany(
        """
        INSERT INTO dividend_payments(company_id, fiscal_year, dividend_type, amount_million)
        VALUES (?, ?, ?, ?);
        """,
        dividend_rows,
    )

    # 2.3 Dividend announcements (purely decorative) -------------------
    announcement_rows = [
        (ticker_to_id["RSG"], date(2018, 10, 25), 0.375),
        (ticker_to_id["RSG"], date(2018, 7, 25), 0.345),
        (ticker_to_id["WM"],  date(2018, 11, 5), 0.465),
        (ticker_to_id["SRCL"], date(2018, 2, 15), 0.150),
    ]
    cur.executemany(
        """
        INSERT INTO dividend_announcements(company_id, announcement_date, dividend_per_share)
        VALUES (?, ?, ?);
        """,
        announcement_rows,
    )

    # ------------------------------------------------------------------
    # 3. Finalise & close
    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB containing dividend data.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where the generated SQLite database should be saved (default: synthetic_finance.db)"
    )
    args = parser.parse_args()

    generate_database(args.output)


if __name__ == "__main__":
    main()
