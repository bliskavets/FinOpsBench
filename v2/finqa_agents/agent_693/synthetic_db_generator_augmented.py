import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
This *augmented* generator builds a richer SQLite database that represents a
small-scale multi-entity insurance group.  Compared with the minimal database
used in the earlier steps, we purposefully:

1. Split information across multiple tables (normalised schema).
2. Represent several subsidiaries – some relevant (Bermuda), some distracting
   (US, Europe, Asia).
3. Record financial metrics at the *subsidiary* granularity, forcing an agent
   to aggregate figures for all Bermuda subsidiaries to recreate the group
   totals given in the scenario.
4. Insert additional, irrelevant tables/rows (e.g., currency exchange rates and
   regulatory capital buffers) to increase the search space.

Although noisier, the answer (income-to-capital ratio for Bermuda in 2009)
remains obtainable by:
    a. Identifying all subsidiaries with region = "Bermuda".
    b. Summing their statutory_net_income and statutory_capital_surplus for
       fiscal_year = 2009.
    c. Computing the percentage.
"""

def build_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Core tables
    # ------------------------------------------------------------------
    cur.execute("DROP TABLE IF EXISTS financial_metrics")
    cur.execute("DROP TABLE IF EXISTS subsidiaries")

    cur.execute(
        """
        CREATE TABLE subsidiaries (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL,
            region  TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            subsidiary_id  INTEGER NOT NULL,
            fiscal_year    INTEGER NOT NULL,
            metric         TEXT NOT NULL,   -- e.g. statutory_capital_surplus
            value          REAL NOT NULL,   -- stored in millions of USD
            unit           TEXT NOT NULL,   -- always 'million_usd' for now
            FOREIGN KEY(subsidiary_id) REFERENCES subsidiaries(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Noise / decoy tables (not required for the solution)
    # ------------------------------------------------------------------
    cur.execute("DROP TABLE IF EXISTS currency_rates")
    cur.execute(
        """
        CREATE TABLE currency_rates (
            year      INTEGER,
            currency  TEXT,
            usd_rate  REAL,
            PRIMARY KEY(year, currency)
        )
        """
    )

    cur.execute("DROP TABLE IF EXISTS regulatory_buffers")
    cur.execute(
        """
        CREATE TABLE regulatory_buffers (
            subsidiary_id INTEGER,
            fiscal_year   INTEGER,
            required_pct  REAL,
            buffer_amt    REAL,
            FOREIGN KEY(subsidiary_id) REFERENCES subsidiaries(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate core tables
    # ------------------------------------------------------------------
    subsidiaries = [
        ("ACE Bermuda Insurance Ltd", "Bermuda"),   # id 1
        ("ACE Bermuda Reinsurance", "Bermuda"),      # id 2
        ("ACE US Holdings", "US"),                    # id 3 (decoy)
        ("ACE Europe SE", "Europe"),                 # id 4 (decoy)
        ("ACE Asia Pacific", "Asia"),                # id 5 (decoy)
    ]
    cur.executemany("INSERT INTO subsidiaries(name, region) VALUES (?, ?)", subsidiaries)

    # Helper to fetch auto-generated IDs so that we do not rely on row order
    cur.execute("SELECT id, name FROM subsidiaries")
    id_lookup = {name: sid for sid, name in cur.fetchall()}

    # Financial data (values in millions USD)
    financial_rows = []

    # Bermuda subsidiaries ‑ figures are deliberately split so that their SUM
    # matches the scenario totals: 2009 surplus 9,299 | income 2,472.
    financial_rows.extend([
        # id 1 ― ACE Bermuda Insurance Ltd
        (id_lookup["ACE Bermuda Insurance Ltd"], 2009, "statutory_capital_surplus", 5000.0, "million_usd"),
        (id_lookup["ACE Bermuda Insurance Ltd"], 2009, "statutory_net_income",      1300.0, "million_usd"),
        (id_lookup["ACE Bermuda Insurance Ltd"], 2008, "statutory_capital_surplus", 3200.0, "million_usd"),
        (id_lookup["ACE Bermuda Insurance Ltd"], 2008, "statutory_net_income",       950.0, "million_usd"),

        # id 2 ― ACE Bermuda Reinsurance
        (id_lookup["ACE Bermuda Reinsurance"], 2009, "statutory_capital_surplus", 4299.0, "million_usd"),
        (id_lookup["ACE Bermuda Reinsurance"], 2009, "statutory_net_income",      1172.0, "million_usd"),
        (id_lookup["ACE Bermuda Reinsurance"], 2008, "statutory_capital_surplus", 3005.0, "million_usd"),
        (id_lookup["ACE Bermuda Reinsurance"], 2008, "statutory_net_income",      1246.0, "million_usd"),
    ])

    # Decoy US subsidiary metrics
    financial_rows.extend([
        (id_lookup["ACE US Holdings"], 2009, "statutory_capital_surplus", 5801.0, "million_usd"),
        (id_lookup["ACE US Holdings"], 2009, "statutory_net_income",        870.0, "million_usd"),
    ])

    # Additional noise – Europe & Asia (different years & metrics)
    financial_rows.extend([
        (id_lookup["ACE Europe SE"], 2009, "statutory_capital_surplus", 2100.0, "million_usd"),
        (id_lookup["ACE Europe SE"], 2009, "statutory_net_income",        400.0, "million_usd"),
        (id_lookup["ACE Asia Pacific"], 2009, "statutory_capital_surplus", 1800.0, "million_usd"),
        (id_lookup["ACE Asia Pacific"], 2009, "statutory_net_income",       350.0, "million_usd"),
    ])

    cur.executemany(
        """
        INSERT INTO financial_metrics (
            subsidiary_id, fiscal_year, metric, value, unit
        ) VALUES (?, ?, ?, ?, ?)
        """,
        financial_rows,
    )

    # ------------------------------------------------------------------
    # Populate decoy tables (optional – not used for answer path)
    # ------------------------------------------------------------------
    currency_rows = [
        (2009, "EUR", 1.39),
        (2009, "GBP", 1.56),
        (2009, "BMD", 1.00),  # Bermuda Dollar pegged to USD
    ]
    cur.executemany(
        "INSERT INTO currency_rates(year, currency, usd_rate) VALUES (?, ?, ?)",
        currency_rows,
    )

    buffer_rows = [
        (id_lookup["ACE Bermuda Insurance Ltd"], 2009, 10.0, 500.0),
        (id_lookup["ACE Bermuda Reinsurance"],   2009, 10.0, 430.0),
    ]
    cur.executemany(
        "INSERT INTO regulatory_buffers(subsidiary_id, fiscal_year, required_pct, buffer_amt) VALUES (?, ?, ?, ?)",
        buffer_rows,
    )

    # Commit and close
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the generated SQLite DB will be stored.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    build_database(db_path)
    print(f"Augmented synthetic database created at {db_path}")


if __name__ == "__main__":
    main()
