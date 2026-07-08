import argparse
import os
import sqlite3
import random
from datetime import datetime

# -----------------------------
# Synthetic DB Generator (Augmented)
# -----------------------------
# This script builds a substantially more elaborate SQLite database than the
# minimal one that exists in `synthetic_db_generator.py`.  It introduces:
#   * Multiple companies (so an agent must pick the correct one)
#   * An indirection layer via metric & company IDs (so several hops are
#     needed to obtain a figure)
#   * A variety of additional metrics / years that are irrelevant to the
#     target question but add noise.
#
# The key facts that must remain accessible are:
#   * Company  = "LKQ"  (id will be 1)
#   * Metric   = "cash and equivalents"  (metric_id will be 1)
#   * Year 2015:  87 397 (in thousands)
#   * Year 2016: 227 400 (in thousands)
#
# The final answer – the delta = 140 003 – is therefore still recoverable,
# but requires at least three distinct look-ups (company → id, metric → id,
# value retrieval) plus a separate arithmetic hop.
# ---------------------------------------------------------------------------

SCHEMA_SQL = """
CREATE TABLE companies (
    company_id INTEGER PRIMARY KEY,
    company_name TEXT UNIQUE NOT NULL
);

CREATE TABLE liquidity_metrics (
    metric_id INTEGER PRIMARY KEY,
    metric_name TEXT UNIQUE NOT NULL
);

CREATE TABLE liquidity_values (
    company_id   INTEGER NOT NULL,
    metric_id    INTEGER NOT NULL,
    fiscal_year  INTEGER NOT NULL,
    value        INTEGER NOT NULL,  -- stored in thousands of USD
    PRIMARY KEY (company_id, metric_id, fiscal_year),
    FOREIGN KEY (company_id)  REFERENCES companies(company_id),
    FOREIGN KEY (metric_id)   REFERENCES liquidity_metrics(metric_id)
);
"""


# Hard-coded core truth that is necessary for the answer
TARGET_COMPANY = "LKQ"
TARGET_METRIC = "cash and equivalents"
TARGET_VALUES = {
    2015: 87397,
    2016: 227400,
}

# Additional synthetic content to increase entropy
OTHER_COMPANIES = [
    "Apex Corp",
    "Delta Ltd",
    "Omega Holdings",
]

OTHER_METRICS = [
    "total debt",
    "current maturities",
    "capacity under credit facilities",
    "availability under credit facilities",
    "total liquidity",
    # some extra red-herring metrics
    "net income",
    "operating cash flow",
]

YEARS = [2014, 2015, 2016, 2017, 2018]


# -----------------------------
# Helper functions
# -----------------------------

def ensure_directory(path: str):
    """Create directory for the DB if it does not yet exist."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)


def random_thousands(min_k: int = 50_000, max_k: int = 4_000_000) -> int:
    """Return a random integer in thousands (helper for noisy data)."""
    return random.randint(min_k, max_k)


# -----------------------------
# Main build routine
# -----------------------------

def build_database(db_path: str):
    # Re-build database from scratch each time to keep things deterministic
    if os.path.isfile(db_path):
        os.remove(db_path)

    ensure_directory(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create schema
    cur.executescript(SCHEMA_SQL)

    # 2. Populate companies table (LKQ first so its ID deterministically = 1)
    companies = [TARGET_COMPANY] + OTHER_COMPANIES
    cur.executemany(
        "INSERT INTO companies (company_name) VALUES (?);",
        [(name,) for name in companies],
    )

    # 3. Populate metrics table (target metric first so its ID deterministically = 1)
    metrics = [TARGET_METRIC] + OTHER_METRICS
    cur.executemany(
        "INSERT INTO liquidity_metrics (metric_name) VALUES (?);",
        [(m,) for m in metrics],
    )

    # 4. Populate values
    #    a. Insert factual data for LKQ & cash and equivalents for 2015/2016
    lkq_id = 1  # because we inserted LKQ first
    cash_metric_id = 1  # inserted first as well
    core_rows = [
        (lkq_id, cash_metric_id, yr, val)
        for yr, val in TARGET_VALUES.items()
    ]

    #    b. Add some additional years for LKQ (randomised values just to look legit)
    for yr in YEARS:
        if yr in TARGET_VALUES:
            continue  # already inserted true values
        core_rows.append((lkq_id, cash_metric_id, yr, random_thousands(60_000, 300_000)))

    #    c. Insert a variety of other metrics and other companies / years
    for company_idx, _ in enumerate(OTHER_COMPANIES, start=2):  # IDs start at 2
        for metric_idx, _ in enumerate(OTHER_METRICS, start=2):  # metric IDs start at 2
            for yr in YEARS:
                core_rows.append((company_idx, metric_idx, yr, random_thousands()))

    # Also insert other metrics for LKQ itself (noise inside the same company)
    for metric_idx, _ in enumerate(OTHER_METRICS, start=2):
        for yr in YEARS:
            # make sure to not accidentally override primary key duplicates
            if (lkq_id, metric_idx, yr) in {(r[0], r[1], r[2]) for r in core_rows}:
                continue
            core_rows.append((lkq_id, metric_idx, yr, random_thousands()))

    # Bulk insert
    cur.executemany(
        "INSERT INTO liquidity_values (company_id, metric_id, fiscal_year, value) VALUES (?, ?, ?, ?);",
        core_rows,
    )

    conn.commit()
    conn.close()


# -----------------------------
# CLI entry-point
# -----------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)
    print(f"[{datetime.utcnow().isoformat()}] Augmented synthetic database built at {args.output}")


if __name__ == "__main__":
    main()
