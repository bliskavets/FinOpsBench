import sqlite3
import argparse
import os
import random

"""Synthetic Database Generator – AUGMENTED VERSION
--------------------------------------------------
This generator produces a *richer* SQLite database than the minimal one that
exists in the base environment.  Additional tables, rows and relationships are
introduced so that an agent must take a longer (multi-hop) path – navigating
from textual factor descriptions ➜ factor identifiers ➜ fiscal years ➜ earnings –
to obtain the numbers required to answer the question.

Only *one* specific fiscal year (2014) is tagged with **both** of the critical
factors:
    • increased consumer spending at CPW
    • unfavourable FX from HDJ
The preceding fiscal year (2013) deliberately lacks one of those factors so
that an intersection-style search is needed.

Several extra, irrelevant factors and fiscal-year links are added to provide
plausible distractions.
"""

# ---------------------------------------------------------------------------
# Core, truthful data used to compute the correct answer
# ---------------------------------------------------------------------------
EARNINGS_DATA = [
    # fiscal_year, earnings_million
    (2011, 120.0),
    (2012, 109.0),
    (2013,  99.0),
    (2014,  90.0),  # <-- key year driven by CPW spending + HDJ FX
    (2015,  92.5),
    (2016,  94.0),
]

FACTOR_DESCRIPTIONS = {
    1: "increased consumer spending at cereal partners worldwide (CPW)",
    2: "unfavorable foreign currency exchange from Häagen-Dazs Japan, Inc. (HDJ)",
    # Distraction / noise factors
    3: "marketing investment growth at CPW",
    4: "commodity price inflation in North America",
    5: "restructuring costs in European bakeries division",
    6: "favourable product mix in Latin America",
}

# Mapping fiscal_year ➜ list[factor_id]
FISCAL_YEAR_FACTORS = {
    2013: [3],              # only marketing investment growth at CPW
    2014: [1, 2],           # the **only** year with BOTH key factors
    2015: [4, 5],
    2016: [6],
    # 2011/2012 intentionally left without factor links (noise)
}

# ---------------------------------------------------------------------------
# Additional irrelevant but realistic looking data to make the DB larger
# ---------------------------------------------------------------------------
QUARTERS = [1, 2, 3, 4]
random.seed(42)  # reproducibility for deterministic builds

NET_SALES_ROWS = []  # (fiscal_year, quarter, net_sales_million)
for year in range(2011, 2017):
    base = 3500 + (year - 2011) * 50  # trending upward slightly
    for q in QUARTERS:
        noise = random.uniform(-100, 100)
        NET_SALES_ROWS.append((year, q, round(base + noise, 2)))

OTHER_METRICS_ROWS = []  # (fiscal_year, metric_name, value)
for year in range(2011, 2017):
    OTHER_METRICS_ROWS.append((year, "sg&a_expense_million", round(random.uniform(400, 700), 1)))
    OTHER_METRICS_ROWS.append((year, "interest_expense_million", round(random.uniform(250, 350), 1)))

# ---------------------------------------------------------------------------
# DB creation helpers
# ---------------------------------------------------------------------------

def create_database(path: str):
    # Ensure directory exists and old DB removed for idempotency
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # -------------------- Core tables --------------------
    cur.execute(
        """
        CREATE TABLE after_tax_earnings (
            fiscal_year INTEGER PRIMARY KEY,
            earnings_million REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE factors (
            factor_id INTEGER PRIMARY KEY,
            description TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fiscal_year_factors (
            fiscal_year INTEGER,
            factor_id INTEGER,
            FOREIGN KEY(fiscal_year) REFERENCES after_tax_earnings(fiscal_year),
            FOREIGN KEY(factor_id)    REFERENCES factors(factor_id),
            PRIMARY KEY (fiscal_year, factor_id)
        );
        """
    )

    # -------------------- Distractor tables --------------------
    cur.execute(
        """
        CREATE TABLE net_sales_by_quarter (
            fiscal_year INTEGER,
            quarter INTEGER,
            net_sales_million REAL,
            PRIMARY KEY (fiscal_year, quarter)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE other_financial_metrics (
            fiscal_year INTEGER,
            metric_name TEXT,
            value REAL,
            PRIMARY KEY (fiscal_year, metric_name)
        );
        """
    )

    # -------------------- Populate core data --------------------
    cur.executemany(
        "INSERT INTO after_tax_earnings VALUES (?, ?);",
        EARNINGS_DATA,
    )

    cur.executemany(
        "INSERT INTO factors VALUES (?, ?);",
        FACTOR_DESCRIPTIONS.items(),
    )

    fy_factor_rows = [
        (fy, fid) for fy, fids in FISCAL_YEAR_FACTORS.items() for fid in fids
    ]
    cur.executemany(
        "INSERT INTO fiscal_year_factors VALUES (?, ?);",
        fy_factor_rows,
    )

    # -------------------- Populate distractor data --------------------
    cur.executemany(
        "INSERT INTO net_sales_by_quarter VALUES (?, ?, ?);",
        NET_SALES_ROWS,
    )

    cur.executemany(
        "INSERT INTO other_financial_metrics VALUES (?, ?, ?);",
        OTHER_METRICS_ROWS,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Entry-point when executed as a script
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()
    create_database(args.output)


if __name__ == "__main__":
    main()
