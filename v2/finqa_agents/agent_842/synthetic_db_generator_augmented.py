import argparse
import os
import random
import sqlite3

"""
Augmented synthetic database generator (fixed).
------------------------------------------------
The original version crashed because the table `obligation_summaries` does **not**
contain a column named `id` – the primary-key (rowid) is implicit.  The correct
column that ties a summary back to its category is **`category_id`**.  The
breakdown loader has been updated accordingly.  No other behavioural changes
have been made.
"""

###############################################################################
# Helpers
###############################################################################

def _connect(db_path: str) -> sqlite3.Connection:
    """Return a writable SQLite connection, making directories as required."""
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    return sqlite3.connect(db_path)


def _create_schema(conn: sqlite3.Connection) -> None:
    """Create the augmented schema used throughout the harder environment."""
    with conn:
        conn.executescript(
            """
            PRAGMA foreign_keys = ON;

            CREATE TABLE IF NOT EXISTS obligation_categories (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                category_name   TEXT UNIQUE NOT NULL,
                description     TEXT
            );

            CREATE TABLE IF NOT EXISTS obligation_summaries (
                category_id     INTEGER NOT NULL,
                total_amount_mn REAL    NOT NULL,
                FOREIGN KEY (category_id) REFERENCES obligation_categories(id)
            );

            CREATE TABLE IF NOT EXISTS obligation_breakdown (
                category_id     INTEGER NOT NULL,
                period_label    TEXT    NOT NULL,
                amount_mn       REAL    NOT NULL,
                FOREIGN KEY (category_id) REFERENCES obligation_categories(id)
            );

            CREATE TABLE IF NOT EXISTS global_financial_metrics (
                metric_name     TEXT PRIMARY KEY,
                metric_value_mn REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS fx_rates (
                ccy      TEXT PRIMARY KEY,
                usd_rate REAL NOT NULL
            );
            """
        )

###############################################################################
# Data population helpers
###############################################################################

def _insert_categories(conn: sqlite3.Connection) -> None:
    rows = [
        ("long_term_debt", "Senior and subordinated notes, various maturities"),
        ("operating_leases", "Rental commitments for facilities and equipment"),
        ("purchase_obligations", "Inventory and other supply-chain commitments"),
        ("total", "Aggregate of all contractual obligations"),
        # Irrelevant / distractor categories
        ("asset_retirement", "Environmental remediation obligations"),
        ("warranty_reserves", "Estimated warranty cash outflows"),
    ]
    with conn:
        conn.executemany(
            "INSERT OR IGNORE INTO obligation_categories (category_name, description) VALUES (?,?)",
            rows,
        )


def _id_for(conn: sqlite3.Connection, category_name: str) -> int:
    cur = conn.execute(
        "SELECT id FROM obligation_categories WHERE category_name = ?",
        (category_name,),
    )
    res = cur.fetchone()
    if res is None:
        raise RuntimeError(f"Category '{category_name}' not found; DB corrupt.")
    return res[0]


def _insert_summaries(conn: sqlite3.Connection):
    core_data = [
        ("long_term_debt", 5342),
        ("operating_leases", 536),
        ("purchase_obligations", 746),
        ("total", 6624),
    ]

    # Real rows
    with conn:
        conn.executemany(
            "INSERT INTO obligation_summaries (category_id, total_amount_mn) VALUES (?,?)",
            [(_id_for(conn, name), amt) for name, amt in core_data],
        )

    # Noise rows
    noise_data = [
        ("asset_retirement", random.uniform(50, 300)),
        ("warranty_reserves", random.uniform(20, 150)),
    ]
    with conn:
        conn.executemany(
            "INSERT INTO obligation_summaries (category_id, total_amount_mn) VALUES (?,?)",
            [(_id_for(conn, name), amt) for name, amt in noise_data],
        )


def _insert_breakdowns(conn: sqlite3.Connection) -> None:
    """Create a fake period breakdown for each obligation category."""
    periods = ["<1y", "1-3y", "3-5y", ">5y"]
    cur = conn.execute("SELECT category_id, total_amount_mn FROM obligation_summaries")
    rows = cur.fetchall()

    with conn:
        for cat_id, total in rows:
            remaining = total
            inserts = []
            # Distribute roughly 70-90 % across first three buckets
            for period in periods[:-1]:
                share = random.uniform(0.15, 0.35)
                amt = round(total * share, 2)
                remaining -= amt
                inserts.append((cat_id, period, amt))
            inserts.append((cat_id, periods[-1], round(max(remaining, 0), 2)))
            conn.executemany(
                "INSERT INTO obligation_breakdown (category_id, period_label, amount_mn) VALUES (?,?,?)",
                inserts,
            )


def _insert_global_metrics(conn: sqlite3.Connection):
    rows = [
        ("contractual_obligations_total", 6624),  # Needed value
        ("cash_and_equivalents", 3710),
        ("net_sales", 19762),
        ("operating_income", 2920),
    ]
    with conn:
        conn.executemany(
            "INSERT OR REPLACE INTO global_financial_metrics (metric_name, metric_value_mn) VALUES (?,?)",
            rows,
        )


def _insert_fx_rates(conn: sqlite3.Connection):
    # Pure distraction
    currencies = ["EUR", "GBP", "JPY", "CAD", "MXN", "AUD"]
    rows = [(ccy, round(random.uniform(0.5, 1.5), 4)) for ccy in currencies]
    with conn:
        conn.executemany(
            "INSERT OR REPLACE INTO fx_rates (ccy, usd_rate) VALUES (?,?)",
            rows,
        )

###############################################################################
# Entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """CLI entry-point for generating the augmented synthetic finance DB."""
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination SQLite file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    conn = _connect(args.output)
    _create_schema(conn)
    _insert_categories(conn)
    _insert_summaries(conn)
    _insert_breakdowns(conn)
    _insert_global_metrics(conn)
    _insert_fx_rates(conn)
    conn.close()


if __name__ == "__main__":
    main()
