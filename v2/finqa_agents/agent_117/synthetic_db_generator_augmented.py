import argparse
import sqlite3
from pathlib import Path
from datetime import date, timedelta
import random

def create_augmented_database(db_path: str):
    """Create a richer synthetic finance database that models equity investments, 
    valuations over time, tax-related metrics and assorted distractor data.
    """

    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Drop old objects if they exist so regeneration is idempotent
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS companies;
        DROP TABLE IF EXISTS equity_positions;
        DROP TABLE IF EXISTS valuations;
        DROP TABLE IF EXISTS tax_metrics;
        /* Distractor tables */
        DROP TABLE IF EXISTS market_indices;
        DROP TABLE IF EXISTS equity_transactions;
        """
    )

    # ------------------------------------------------------------------
    # Core tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            ticker TEXT,
            country TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE equity_positions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            acquisition_date TEXT NOT NULL,
            cost_basis_mil REAL NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE valuations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            valuation_date TEXT NOT NULL,
            fair_value_mil REAL NOT NULL,
            source TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE tax_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            metric_date TEXT NOT NULL,
            unrealized_gain_net_of_tax_mil REAL NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Distractor / noise tables (not needed for the answer but make the
    # environment more realistic and harder for agents)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE market_indices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            index_name TEXT NOT NULL,
            index_level REAL NOT NULL,
            observation_date TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE equity_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            txn_date TEXT NOT NULL,
            txn_type TEXT NOT NULL,    -- BUY / SELL / DIVIDEND
            quantity INTEGER NOT NULL,
            price_per_share REAL NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate core data
    # ------------------------------------------------------------------
    companies = [
        ("bm&fbovespa s.a .", "BVMF", "Brazil"),
        ("bolsa mexicana de valores s.a.b . de c.v .", "BMV", "Mexico"),
        ("imarex asa", "IMRX", "Norway"),
        ("london stock exchange group plc", "LSE", "United Kingdom"),
        ("nasdaq, inc.", "NDAQ", "United States")
    ]

    cur.executemany("INSERT INTO companies (name, ticker, country) VALUES (?, ?, ?)", companies)
    conn.commit()

    # Map company name -> id for convenience
    cur.execute("SELECT id, name FROM companies")
    company_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------- equity_positions ---------------------------
    # Acquisition dates are intentionally varied
    positions = [
        # cost basis in millions
        (company_id_map["bm&fbovespa s.a ."], "2009-05-15", 262.9),
        (company_id_map["bolsa mexicana de valores s.a.b . de c.v ."], "2010-08-03", 17.3),
        (company_id_map["imarex asa"], "2007-11-21", 2014.0),
        (company_id_map["london stock exchange group plc"], "2008-02-12", 380.0),
        (company_id_map["nasdaq, inc."], "2011-06-30", 125.5)
    ]
    cur.executemany(
        """
        INSERT INTO equity_positions (company_id, acquisition_date, cost_basis_mil)
        VALUES (?, ?, ?)
        """,
        positions,
    )

    # ------------------- valuations ---------------------------------
    # Helper for generating random historical valuations (mostly noise)
    def random_walk(start: float, n_years: int = 5):
        vals = [start]
        for _ in range(n_years):
            change = random.uniform(-0.15, 0.25)
            vals.append(max(0.1, vals[-1] * (1 + change)))
        return vals[1:]

    valuation_rows = []
    for name, ticker, _ in companies:
        cid = company_id_map[name]
        base_fv = {
            "bm&fbovespa s.a .": 690.6,
            "bolsa mexicana de valores s.a.b . de c.v .": 29.3,
            "imarex asa": 1.8,
            "london stock exchange group plc": 550.0,
            "nasdaq, inc.": 300.5,
        }[name]
        # Most recent value (2012-12-31) — critical for the task
        valuation_rows.append((cid, "2012-12-31", base_fv, "Annual Report"))

        # Add four earlier year-end valuations as noise
        prior_vals = random_walk(base_fv * 0.8, 4)  # starting lower to mimic growth
        for i, fv in enumerate(prior_vals, start=1):
            year = 2012 - i
            valuation_rows.append((cid, f"{year}-12-31", round(fv, 2), "Historical"))

    cur.executemany(
        """
        INSERT INTO valuations (company_id, valuation_date, fair_value_mil, source)
        VALUES (?, ?, ?, ?)
        """,
        valuation_rows,
    )

    # ------------------- tax_metrics --------------------------------
    tax_rows = [
        (company_id_map["bm&fbovespa s.a ."], "2012-12-31", 271.4),
        (company_id_map["bolsa mexicana de valores s.a.b . de c.v ."], "2012-12-31", 7.6),
        (company_id_map["imarex asa"], "2012-12-31", 1.1),
        (company_id_map["london stock exchange group plc"], "2012-12-31", 90.7),
        (company_id_map["nasdaq, inc."], "2012-12-31", 40.3)
    ]

    cur.executemany(
        """
        INSERT INTO tax_metrics (company_id, metric_date, unrealized_gain_net_of_tax_mil)
        VALUES (?, ?, ?)
        """,
        tax_rows,
    )

    # ------------------------------------------------------------------
    # Populate distractor data
    # ------------------------------------------------------------------
    # Market indices: simple random levels
    indices = ["S&P 500", "FTSE 100", "BOVESPA", "IPC Mexico"]
    index_rows = []
    base_levels = {"S&P 500": 1400, "FTSE 100": 5700, "BOVESPA": 58000, "IPC Mexico": 41000}
    for idx in indices:
        level = base_levels[idx]
        for yr in range(2008, 2013):
            level *= random.uniform(0.85, 1.2)
            index_rows.append((idx, round(level, 2), f"{yr}-12-31"))
    cur.executemany(
        "INSERT INTO market_indices (index_name, index_level, observation_date) VALUES (?, ?, ?)",
        index_rows,
    )

    # Equity transactions: random noise, not used in solution
    txn_rows = []
    for cid in company_id_map.values():
        base_date = date(2008, 1, 1)
        for _ in range(3):
            delta = timedelta(days=random.randint(100, 1400))
            txn_date = base_date + delta
            txn_rows.append(
                (
                    cid,
                    txn_date.isoformat(),
                    random.choice(["BUY", "SELL", "DIVIDEND"]),
                    random.randint(1000, 25000),
                    round(random.uniform(10, 150), 2),
                )
            )
    cur.executemany(
        """
        INSERT INTO equity_transactions (company_id, txn_date, txn_type, quantity, price_per_share)
        VALUES (?, ?, ?, ?, ?)
        """,
        txn_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database with richer schema and data.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
