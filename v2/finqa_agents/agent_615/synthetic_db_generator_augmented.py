import argparse
import sqlite3
from datetime import datetime
from random import uniform, choice, randint

"""
synthetic_db_generator_augmented.py
-----------------------------------
This augmented generator builds a *richer* SQLite database than the minimal
version.  The goal is to turn a previously single-table lookup into a slightly
more involved, multi-hop relational query while still keeping the ground-truth
information intact.

Schema overview
===============
1. categories
   id INTEGER  PK
   name TEXT UNIQUE            e.g. "capital_assumptions"
   description TEXT            long form description

2. metrics
   id INTEGER  PK
   category_id INTEGER  FK → categories(id)
   metric_code TEXT UNIQUE     canonical snake_case code (e.g. "weighted_avg_risk_free_rate")
   metric_label TEXT           human readable label

3. metric_values
   id INTEGER  PK
   metric_id INTEGER  FK → metrics(id)
   fiscal_year INTEGER         calendar year of the assumption
   value_percentage REAL       stored as a numeric percentage (e.g. 1.58 for 1.58 %)

Design decisions
================
•  The key numbers required by the task (risk-free rate & dividend yield for
   2013) are still present but live three tables away from discovery.
•  Extra categories / metrics / fiscal years are inserted to act as distractors.
•  The generator purposefully sprinkles random values for the distractors so
   that agents must select the *correct* metric AND the right fiscal year.
"""

###############################################################################
# Helper utilities
###############################################################################

def _exec(cur, sql: str, params: tuple | None = None):
    """Convenience wrapper around cursor.execute with sane defaults."""
    if params is None:
        cur.execute(sql)
    else:
        cur.execute(sql, params)

###############################################################################
# Main builder
###############################################################################

def build_database(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1) Create tables
    # ------------------------------------------------------------------
    _exec(cur, """
        CREATE TABLE IF NOT EXISTS categories (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL,
            description  TEXT
        );
    """)

    _exec(cur, """
        CREATE TABLE IF NOT EXISTS metrics (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id   INTEGER NOT NULL,
            metric_code   TEXT UNIQUE NOT NULL,
            metric_label  TEXT,
            FOREIGN KEY (category_id) REFERENCES categories(id)
        );
    """)

    _exec(cur, """
        CREATE TABLE IF NOT EXISTS metric_values (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_id       INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            value_percentage REAL,
            FOREIGN KEY (metric_id) REFERENCES metrics(id)
        );
    """)

    # ------------------------------------------------------------------
    # 2) Insert canonical categories
    # ------------------------------------------------------------------
    categories = [
        ("capital_assumptions", "Assumptions related to capital structure."),
        ("market_metrics", "Market-based performance metrics."),
        ("operational_indicators", "Various operational KPIs used internally."),
    ]

    for name, description in categories:
        _exec(cur, "INSERT OR IGNORE INTO categories (name, description) VALUES (?, ?);", (name, description))

    # Map category name → id for convenience
    _exec(cur, "SELECT id, name FROM categories;")
    cat_id_map = {name: cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # 3) Insert metrics (some useful, many irrelevant)
    # ------------------------------------------------------------------
    metrics = [
        # === Capital assumptions – the ones that matter ===
        (cat_id_map["capital_assumptions"], "weighted_avg_risk_free_rate", "Weighted-Average Risk-Free Rate (%)"),
        (cat_id_map["capital_assumptions"], "dividend_yield", "Dividend Yield (%)"),
        (cat_id_map["capital_assumptions"], "weighted_avg_volatility", "Weighted-Average Volatility (%)"),
        (cat_id_map["capital_assumptions"], "grant_date_fair_value", "Grant-Date Fair Value ($)") ,

        # === Distractor metrics in other categories ===
        (cat_id_map["market_metrics"],    "beta_adjusted_return", "Beta-Adjusted Return (%)"),
        (cat_id_map["market_metrics"],    "sharpe_ratio", "Annualised Sharpe Ratio"),
        (cat_id_map["operational_indicators"], "units_sold_growth", "YoY Units Sold Growth (%)"),
    ]

    for cat_id, code, label in metrics:
        _exec(cur, "INSERT OR IGNORE INTO metrics (category_id, metric_code, metric_label) VALUES (?, ?, ?);", (cat_id, code, label))

    # Map metric_code → id
    _exec(cur, "SELECT id, metric_code FROM metrics;")
    metric_id_map = {code: mid for mid, code in cur.fetchall()}

    # ------------------------------------------------------------------
    # 4) Insert metric values across several fiscal years
    # ------------------------------------------------------------------
    current_year = datetime.utcnow().year
    years_to_populate = list(range(2009, current_year + 1))  # 2009-present

    # Helper to insert (with possible override)
    def add_value(metric_code: str, fiscal_year: int, value: float):
        _exec(cur, """
            INSERT INTO metric_values (metric_id, fiscal_year, value_percentage)
            VALUES (?, ?, ?);
        """, (metric_id_map[metric_code], fiscal_year, value))

    # 4.a) Ground-truth values for 2013 (DO NOT CHANGE!)
    add_value("weighted_avg_risk_free_rate", 2013, 1.58)
    add_value("dividend_yield",             2013, 1.00)

    # Populate other metrics & other years with random data so that the agent
    # can be distracted if it does not focus on (metric_code, fiscal_year).
    for metric_code in metric_id_map.keys():
        for yr in years_to_populate:
            # Skip the years we already inserted definitive values for
            if (metric_code in {"weighted_avg_risk_free_rate", "dividend_yield"}) and yr == 2013:
                continue
            # Generate plausible but irrelevant numbers
            if metric_code == "weighted_avg_risk_free_rate":
                rnd = round(uniform(0.5, 4.0), 2)
            elif metric_code == "dividend_yield":
                rnd = round(uniform(0.0, 3.5), 2)
            elif metric_code == "weighted_avg_volatility":
                rnd = round(uniform(25.0, 60.0), 2)
            elif metric_code == "grant_date_fair_value":
                rnd = round(uniform(2.0, 10.0), 2)
            else:  # other distractor metrics
                rnd = round(uniform(-10.0, 15.0), 2)
            add_value(metric_code, yr, rnd)

    # ------------------------------------------------------------------
    # 5) Commit & close
    # ------------------------------------------------------------------
    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Destination path for the SQLite DB file.")
    args = parser.parse_args()

    build_database(args.output)
    print(f"[synthetic_db_generator_augmented] Database successfully written to {args.output}")


if __name__ == "__main__":
    main()
