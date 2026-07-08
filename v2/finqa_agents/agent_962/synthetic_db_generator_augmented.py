import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py

Creates an *augmented* synthetic SQLite database for the municipal-bond
securitisation scenario.  Compared with the basic version, the augmented
schema introduces several extra tables, finer-grained (quarterly) data and a
variety of irrelevant but plausible financial tables whose presence is meant
to distract an uninformed agent.  The ground-truth numbers required to answer
our upstream question are still present but now live behind a few indirection
layers.

Schema overview (only the pieces relevant to the task are documented):

1. years                – master table of calendar years
2. transaction_types    – normalised list of metric / transaction labels
3. metrics_by_year      – *annual* aggregates for (year, transaction_type)
4. quarters             – quarters per year (1–4)
5. quarterly_metrics    – *quarterly* figures for (quarter, transaction_type)

Several purely decorative tables are also created (derivative_contracts,
structured_investment_vehicles, etc.) but are not documented here because
agents do not need them.

Usage (stand-alone):
    python synthetic_db_generator_augmented.py --output synthetic_finance.db

Any existing database at the target path will be dropped and recreated.
"""

# --------------------------- helpers ------------------------------------- #

def connect(db_path: Path) -> sqlite3.Connection:
    """Open a SQLite connection and switch on foreign-key constraints."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# --------------------------- schema -------------------------------------- #

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        DROP TABLE IF EXISTS quarterly_metrics;
        DROP TABLE IF EXISTS quarters;
        DROP TABLE IF EXISTS metrics_by_year;
        DROP TABLE IF EXISTS transaction_types;
        DROP TABLE IF EXISTS years;

        -- distraction tables (drop first to satisfy FK ordering)
        DROP TABLE IF EXISTS derivative_contracts;
        DROP TABLE IF EXISTS structured_investment_vehicles;
        DROP TABLE IF EXISTS investment_funds;
        """
    )

    # Core tables
    cur.execute(
        """
        CREATE TABLE years (
            year_id INTEGER PRIMARY KEY AUTOINCREMENT,
            calendar_year INTEGER NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE transaction_types (
            type_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE metrics_by_year (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            type_id INTEGER NOT NULL,
            amount_billion REAL,
            UNIQUE(year_id, type_id),
            FOREIGN KEY(year_id) REFERENCES years(year_id) ON DELETE CASCADE,
            FOREIGN KEY(type_id) REFERENCES transaction_types(type_id) ON DELETE CASCADE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE quarters (
            quarter_id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_id INTEGER NOT NULL,
            quarter INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            UNIQUE(year_id, quarter),
            FOREIGN KEY(year_id) REFERENCES years(year_id) ON DELETE CASCADE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE quarterly_metrics (
            qmetric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            quarter_id INTEGER NOT NULL,
            type_id INTEGER NOT NULL,
            amount_billion REAL,
            FOREIGN KEY(quarter_id) REFERENCES quarters(quarter_id) ON DELETE CASCADE,
            FOREIGN KEY(type_id) REFERENCES transaction_types(type_id) ON DELETE CASCADE
        );
        """
    )

    # A handful of irrelevant / noise tables ------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE derivative_contracts (
            contract_id INTEGER PRIMARY KEY,
            counterparty TEXT,
            notionals_billion REAL,
            maturity_date TEXT
        );

        CREATE TABLE structured_investment_vehicles (
            siv_id INTEGER PRIMARY KEY,
            senior_debt_outstanding_billion REAL,
            junior_notes_outstanding_billion REAL,
            manager TEXT
        );

        CREATE TABLE investment_funds (
            fund_id INTEGER PRIMARY KEY,
            asset_class TEXT,
            committed_capital_billion REAL,
            irr REAL
        );
        """
    )

    conn.commit()


# --------------------------- data ---------------------------------------- #

CORE_YEARS = [2006, 2007, 2008, 2009]

TRANSACTION_TYPES = [
    ("proceeds from new securitizations", "municipal_bond"),
    (
        "cash flows received on retained interests and other net cash flows",
        "municipal_bond",
    ),
    ("maintenance expense", "costs"),  # distraction
    ("hedge gains / losses", "derivatives"),  # distraction
]

# Ground-truth numbers for proceeds from new securitizations (in billions)
ANNUAL_PROCEEDS = {
    2006: 20.14,  # interpretation of the scenario's "2014" typo
    2007: 10.5,
    2008: 1.2,
    2009: 3.8,  # random filler for noise
}

OTHER_METRICS_ANNUAL = {
    2007: {
        "cash flows received on retained interests and other net cash flows": 2.3,
        "maintenance expense": 0.4,
    },
    2008: {
        "cash flows received on retained interests and other net cash flows": 0.5,
        "maintenance expense": 0.6,
    },
}


def populate_core_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert years
    year_id_map = {}
    for yr in CORE_YEARS:
        cur.execute("INSERT INTO years(calendar_year) VALUES (?);", (yr,))
        year_id_map[yr] = cur.lastrowid

    # Insert transaction types
    type_id_map = {}
    for name, cat in TRANSACTION_TYPES:
        cur.execute(
            "INSERT INTO transaction_types(name, category) VALUES (?, ?);", (name, cat)
        )
        type_id_map[name] = cur.lastrowid

    # Annual aggregates ----------------------------------------------------
    for yr, proceeds in ANNUAL_PROCEEDS.items():
        cur.execute(
            """
            INSERT INTO metrics_by_year(year_id, type_id, amount_billion)
            VALUES (?, ?, ?);
            """,
            (year_id_map[yr], type_id_map["proceeds from new securitizations"], proceeds),
        )

    # Insert other annual metrics (noise & supporting rows)
    for yr, metrics in OTHER_METRICS_ANNUAL.items():
        for metric_name, amount in metrics.items():
            cur.execute(
                "INSERT INTO metrics_by_year(year_id, type_id, amount_billion) VALUES (?,?,?);",
                (year_id_map[yr], type_id_map[metric_name], amount),
            )

    # Quarterly breakdown for proceeds (sums to annual) --------------------
    for yr, total in ANNUAL_PROCEEDS.items():
        quarters = [1, 2, 3, 4]
        # Simple equal split but we introduce small random noise that still sums to total
        random.seed(yr)  # deterministic per year
        splits = [round(total / 4 + random.uniform(-0.05, 0.05), 3) for _ in quarters]
        # Renormalise to exact total
        correction = total - sum(splits)
        splits[-1] += correction  # adjust Q4

        for qtr, amt in zip(quarters, splits):
            # insert quarter row if needed
            cur.execute(
                "INSERT INTO quarters(year_id, quarter) VALUES (?, ?)", (year_id_map[yr], qtr)
            )
            quarter_id = cur.lastrowid
            cur.execute(
                "INSERT INTO quarterly_metrics(quarter_id, type_id, amount_billion) VALUES (?,?,?);",
                (quarter_id, type_id_map["proceeds from new securitizations"], amt),
            )

    conn.commit()


# --------------------------- distractions -------------------------------- #

def populate_noise(conn: sqlite3.Connection):
    """Populate the distraction tables with meaningless but plausible rows."""
    cur = conn.cursor()

    # derivative_contracts
    for i in range(10):
        cur.execute(
            "INSERT INTO derivative_contracts(counterparty, notionals_billion, maturity_date) VALUES (?,?,?);",
            (f"Counterparty_{i}", round(random.uniform(0.5, 5.0), 2), f"20{10+i}-12-31"),
        )

    # structured_investment_vehicles
    for i in range(5):
        cur.execute(
            "INSERT INTO structured_investment_vehicles(senior_debt_outstanding_billion, junior_notes_outstanding_billion, manager) VALUES (?,?,?);",
            (
                round(random.uniform(1, 8), 2),
                round(random.uniform(0.1, 2), 2),
                f"Manager_{i}",
            ),
        )

    # investment_funds
    classes = ["private_equity", "real_estate", "infrastructure", "hedge_fund"]
    for i, cls in enumerate(classes):
        cur.execute(
            "INSERT INTO investment_funds(asset_class, committed_capital_billion, irr) VALUES (?,?,?);",
            (cls, round(random.uniform(0.2, 3.0), 2), round(random.uniform(5, 25), 1)),
        )

    conn.commit()


# --------------------------- main builder -------------------------------- #

def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()
    conn = connect(db_path)
    try:
        create_schema(conn)
        populate_core_data(conn)
        populate_noise(conn)
    finally:
        conn.close()


# ------------------------------------------------------------------------- #

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("synthetic_finance.db"),
        help="Output path for the SQLite DB",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"Augmented synthetic database written to {args.output.resolve()}")


if __name__ == "__main__":
    main()
