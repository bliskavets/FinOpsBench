import argparse
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Augmented synthetic datasets
# ---------------------------------------------------------------------------
CURRENCIES = [
    {"code": "USD", "name": "United States Dollar", "usd_rate": 1.0},
    {"code": "EUR", "name": "Euro", "usd_rate": 1.12},
    {"code": "CAD", "name": "Canadian Dollar", "usd_rate": 0.78},
]

BENCHMARKS = [
    {"name": "WTI Crude Oil", "unit": "USD per bbl"},
    {"name": "Western Canadian Select", "unit": "USD per bbl"},
    {"name": "AECO Natural Gas Sales Index", "unit": "USD per mmbtu"},
    {"name": "Henry Hub Natural Gas", "unit": "USD per mmbtu"},  # decoy
]

WTI_PRICES_USD = {2011: 95.11, 2010: 79.61, 2009: 62.09}
WTI_PRICES_EUR = {year: round(price / 1.12, 2) for year, price in WTI_PRICES_USD.items()}

OTHER_BENCHMARK_PRICES = {
    "Western Canadian Select": {2011: 77.97, 2010: 65.31, 2009: 52.13},
    "AECO Natural Gas Sales Index": {2011: 3.68, 2010: 3.89, 2009: 3.49},
    "Henry Hub Natural Gas": {2011: 4.04, 2010: 4.37, 2009: 3.95},
}


# ---------------------------------------------------------------------------
# Database builder
# ---------------------------------------------------------------------------

def build_database(db_path: str = DEFAULT_DB_PATH):
    """Create or overwrite the augmented SQLite database."""
    # Ensure directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        # Make sure foreign keys are enforced
        cur.execute("PRAGMA foreign_keys = ON;")

        # ------------------------------------------------------------------
        # Drop pre-existing tables from the *simple* environment (if any).
        # This avoids column-mismatch errors when re-using the same DB file.
        # ------------------------------------------------------------------
        cur.executescript(
            """
            DROP TABLE IF EXISTS benchmark_prices;
            DROP TABLE IF EXISTS benchmarks;
            DROP TABLE IF EXISTS currencies;
            """
        )

        # ------------------------------------------------------------------
        # Create fresh schema
        # ------------------------------------------------------------------
        cur.executescript(
            """
            CREATE TABLE currencies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                usd_rate REAL NOT NULL
            );

            CREATE TABLE benchmarks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                unit TEXT NOT NULL
            );

            CREATE TABLE benchmark_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                benchmark_id INTEGER NOT NULL,
                year INTEGER NOT NULL,
                price REAL NOT NULL,
                currency_id INTEGER NOT NULL,
                UNIQUE (benchmark_id, year, currency_id),
                FOREIGN KEY (benchmark_id) REFERENCES benchmarks(id) ON DELETE CASCADE,
                FOREIGN KEY (currency_id) REFERENCES currencies(id) ON DELETE CASCADE
            );
            """
        )

        # ------------------------------------------------------------------
        # Insert currencies
        # ------------------------------------------------------------------
        for curr in CURRENCIES:
            cur.execute(
                """INSERT OR IGNORE INTO currencies (code, name, usd_rate)
                       VALUES (:code, :name, :usd_rate)""",
                curr,
            )
        currency_lookup = {code: cid for cid, code in cur.execute("SELECT id, code FROM currencies")}

        # ------------------------------------------------------------------
        # Insert benchmarks
        # ------------------------------------------------------------------
        for bench in BENCHMARKS:
            cur.execute(
                """INSERT OR IGNORE INTO benchmarks (name, unit)
                       VALUES (:name, :unit)""",
                bench,
            )
        benchmark_lookup = {name: bid for bid, name in cur.execute("SELECT id, name FROM benchmarks")}

        cid_usd = currency_lookup["USD"]
        cid_eur = currency_lookup["EUR"]

        # ------------------------------------------------------------------
        # Essential WTI USD series
        # ------------------------------------------------------------------
        bid_wti = benchmark_lookup["WTI Crude Oil"]
        for year, price in WTI_PRICES_USD.items():
            cur.execute(
                """INSERT OR REPLACE INTO benchmark_prices (benchmark_id, year, price, currency_id)
                       VALUES (?, ?, ?, ?)""",
                (bid_wti, year, price, cid_usd),
            )

        # ------------------------------------------------------------------
        # Decoy WTI EUR series
        # ------------------------------------------------------------------
        for year, price in WTI_PRICES_EUR.items():
            cur.execute(
                """INSERT OR REPLACE INTO benchmark_prices (benchmark_id, year, price, currency_id)
                       VALUES (?, ?, ?, ?)""",
                (bid_wti, year, price, cid_eur),
            )

        # ------------------------------------------------------------------
        # Other benchmark series (noise)
        # ------------------------------------------------------------------
        for bench_name, series in OTHER_BENCHMARK_PRICES.items():
            bid = benchmark_lookup[bench_name]
            for year, price in series.items():
                cur.execute(
                    """INSERT OR REPLACE INTO benchmark_prices (benchmark_id, year, price, currency_id)
                           VALUES (?, ?, ?, ?)""",
                    (bid, year, price, cid_usd),
                )

        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default=DEFAULT_DB_PATH, help="Path to SQLite DB file")
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()