import argparse
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import List

###############################################################################
# Synthetic **augmented** finance database generator
# --------------------------------------------------
# Compared with the baseline generator, the augmented version introduces a
# richer schema and plenty of additional (distractor) data so that the answer
# to the ElderTrust leverage-ratio question is still present **but hidden in a
# deeper structure**.
###############################################################################

DB_DEFAULT_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def random_date(start: date, end: date) -> str:
    """Return a random ISO date between *start* and *end*."""
    delta = end - start
    return (start + timedelta(days=random.randint(0, delta.days))).isoformat()


def create_tables(cur: sqlite3.Cursor):
    """Create all tables required by the augmented schema."""

    cur.executescript(
        """
        DROP TABLE IF EXISTS companies;
        DROP TABLE IF EXISTS acquisitions;
        DROP TABLE IF EXISTS acquisition_financials;
        DROP TABLE IF EXISTS yearly_balance_sheets;

        -- Master list of companies (both acquirers and targets)
        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            sector  TEXT NOT NULL
        );

        -- Acquisition events; one row per transaction
        CREATE TABLE acquisitions (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            acquirer_company_id INTEGER NOT NULL,
            target_company_id   INTEGER NOT NULL,
            announcement_date   TEXT NOT NULL,          -- ISO-8601
            close_date          TEXT,                   -- may be NULL if pending
            consideration_type  TEXT NOT NULL,          -- e.g. 'cash', 'stock', 'mixed'
            total_consideration_mil REAL NOT NULL,      -- headline price (in millions)
            FOREIGN KEY (acquirer_company_id) REFERENCES companies(id),
            FOREIGN KEY (target_company_id)   REFERENCES companies(id)
        );

        -- Per-acquisition detailed financial metrics.  A long narrow table so
        -- that extracting a single metric requires filtering/aggregation.
        CREATE TABLE acquisition_financials (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id INTEGER NOT NULL,
            metric         TEXT NOT NULL,      -- e.g. 'total_assets_acquired'
            amount_mil     REAL NOT NULL,      -- value in millions
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        );

        -- Year-end balance sheets for *all* companies, mostly noise for this task.
        CREATE TABLE yearly_balance_sheets (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            total_assets_mil REAL NOT NULL,
            total_liab_mil   REAL NOT NULL,
            cash_mil         REAL NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )


def insert_company(cur: sqlite3.Cursor, name: str, sector: str) -> int:
    cur.execute("INSERT INTO companies(name, sector) VALUES(?, ?)", (name, sector))
    return cur.lastrowid


def populate_noise_companies(cur: sqlite3.Cursor, n: int) -> List[int]:
    sectors = ["Healthcare", "Technology", "Real Estate", "Finance", "Energy"]
    ids = []
    for i in range(n):
        name = f"NoiseCo_{i+1}"
        sector = random.choice(sectors)
        ids.append(insert_company(cur, name, sector))
    return ids


def populate_yearly_balance_sheets(cur: sqlite3.Cursor, company_ids: List[int], start_year: int = 2000, end_year: int = 2005):
    for cid in company_ids:
        for yr in range(start_year, end_year + 1):
            total_assets = round(random.uniform(100, 2000), 2)
            total_liab = round(total_assets * random.uniform(0.2, 0.9), 2)
            cash = round(random.uniform(5, 300), 2)
            cur.execute(
                """INSERT INTO yearly_balance_sheets(company_id, fiscal_year, total_assets_mil, total_liab_mil, cash_mil)
                   VALUES(?,?,?,?,?)""",
                (cid, yr, total_assets, total_liab, cash),
            )


def create_eldertrust_transaction(cur: sqlite3.Cursor, acquirer_id: int, eldertrust_id: int):
    """Insert the real ElderTrust transaction data (the *only* ground-truth row)."""
    # 1) Acquisition row
    cur.execute(
        """INSERT INTO acquisitions(
                acquirer_company_id, target_company_id, announcement_date, close_date,
                consideration_type, total_consideration_mil
            ) VALUES(?,?,?,?,?,?)""",
        (
            acquirer_id,
            eldertrust_id,
            "2004-01-29",      # announcement (arbitrary within scenario context)
            "2004-02-05",      # close date as per scenario
            "cash",            # all-cash transaction
            184.0,             # headline price (in millions) per scenario text
        ),
    )
    acquisition_id = cur.lastrowid

    # 2) Detailed financial metrics for ElderTrust acquisition
    metrics = {
        "real_estate_investments": 162.0,
        "cash_and_cash_equivalents": 28.0,
        "other_assets": 5.0,
        "total_assets_acquired": 195.0,
        "notes_payable_and_other_debt": 83.0,
        "accounts_payable_and_other_accrued_liabilities": 2.0,
        "total_liabilities_assumed": 85.0,
        "net_assets_acquired": 110.0,
    }
    for metric, amount in metrics.items():
        cur.execute(
            "INSERT INTO acquisition_financials(acquisition_id, metric, amount_mil) VALUES(?,?,?)",
            (acquisition_id, metric, amount),
        )


def populate_noise_acquisitions(cur: sqlite3.Cursor, acquirer_id: int, target_ids: List[int]):
    """Generate a bunch of irrelevant acquisition rows with random financials."""
    for tid in target_ids:
        announce = random_date(date(2001, 1, 1), date(2004, 12, 31))
        close = random_date(date(2001, 1, 2), date(2005, 6, 30))
        consideration = random.choice(["cash", "stock", "mixed"])
        price = round(random.uniform(20, 500), 2)

        cur.execute(
            """INSERT INTO acquisitions(acquirer_company_id, target_company_id, announcement_date, close_date, consideration_type, total_consideration_mil)
               VALUES(?,?,?,?,?,?)""",
            (acquirer_id, tid, announce, close, consideration, price),
        )
        acq_id = cur.lastrowid

        # Insert some arbitrary metrics (**not** needed for the task)
        metrics = {
            "total_assets_acquired": round(random.uniform(30, 1000), 2),
            "total_liabilities_assumed": round(random.uniform(5, 800), 2),
            "goodwill": round(random.uniform(0, 300), 2),
        }
        for m, amt in metrics.items():
            cur.execute(
                "INSERT INTO acquisition_financials(acquisition_id, metric, amount_mil) VALUES(?,?,?)",
                (acq_id, m, amt),
            )

# ---------------------------------------------------------------------------
# Main entry-point
# ---------------------------------------------------------------------------

def generate_augmented_db(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_tables(cur)

    # Insert companies
    ventas_id = insert_company(cur, "Ventas Inc.", "Real Estate")
    eldertrust_id = insert_company(cur, "ElderTrust", "Healthcare")

    # A bunch of random companies for noise
    noise_company_ids = populate_noise_companies(cur, n=15)

    # Year-end balance sheets for all companies (incl. noise)
    populate_yearly_balance_sheets(cur, [ventas_id, eldertrust_id] + noise_company_ids)

    # Insert the true ElderTrust transaction with metric details
    create_eldertrust_transaction(cur, acquirer_id=ventas_id, eldertrust_id=eldertrust_id)

    # Insert lots of irrelevant acquisitions (Ventas buying random companies)
    populate_noise_acquisitions(cur, acquirer_id=ventas_id, target_ids=noise_company_ids)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite DB will be written",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)


if __name__ == "__main__":
    main()
