"""synthetic_db_generator_augmented.py
-----------------------------------------------------------------------
Creates a *richer* SQLite database than the minimal version produced by
`synthetic_db_generator.py`.  The goal is to make the environment more
realistic (and therefore harder for an LLM agent) while still keeping
all information required to answer the target question:

    "What was the average total property & casualty investment earnings
     net realized capital gains from 2002 to 2004?"

Design choices for added complexity:
1.  The single-row table from the base version is now split into a small
    relational schema (`metrics`, `periods`, `yearly_values`). An agent
    must conceptually join these tables via high-level tools.
2.  Dozens of *distractor* metrics are inserted so that simple pattern
    matching is less reliable.
3.  Quarterly values are stored in addition to the full-year ("FY")
    figures.  Only the FY rows are relevant to the desired answer, but
    an agent that fetches all rows indiscriminately may obtain the
    wrong numbers.
4.  Each row also carries a `unit` column; for the target metric the
    unit is "USD million" but most distractors use percentages.  Agents
    must therefore filter for the correct unit and/or period.

Despite the extra noise, the *ground-truth* figures remain identical to
those in the scenario description:
    2002: –44.0  |  2003: 165.0  |  2004: 87.0  (all after-tax, FY)
-----------------------------------------------------------------------
"""
from __future__ import annotations

import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# --------------------------------------------------------------------
# Database schema -----------------------------------------------------
# --------------------------------------------------------------------
DB_SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS metrics (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT UNIQUE NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS periods (
    code        TEXT PRIMARY KEY,     -- e.g. FY, Q1, Q2, Q3, Q4
    full_name   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS yearly_values (
    metric_id   INTEGER NOT NULL,
    year        INTEGER NOT NULL,
    period_code TEXT NOT NULL,
    value       REAL NOT NULL,
    unit        TEXT NOT NULL,
    PRIMARY KEY (metric_id, year, period_code),
    FOREIGN KEY (metric_id)  REFERENCES metrics(id)  ON DELETE CASCADE,
    FOREIGN KEY (period_code) REFERENCES periods(code) ON DELETE CASCADE
);
"""

# --------------------------------------------------------------------
# Core data for the **target** metric (ground-truth) ------------------
# --------------------------------------------------------------------
TARGET_METRIC_NAME = "net_realized_capital_gains_after_tax"
TARGET_DESCRIPTION = (
    "Total property & casualty investment earnings – net realised "
    "capital gains (after tax). Reported annually in USD millions."
)
TARGET_UNIT = "USD million"
TARGET_VALUES: List[Tuple[int, float]] = [
    (2002, -44.0),
    (2003, 165.0),
    (2004, 87.0),
]

# --------------------------------------------------------------------
# Helpers to fabricate *distractor* metrics ---------------------------
# --------------------------------------------------------------------
_DISTRACTOR_NAMES = [
    "expense_ratio", "loss_ratio", "combined_ratio", "policyholder_dividend_ratio",
    "investment_yield_after_tax", "catastrophe_ratio", "underwriting_profit_margin",
    "premium_growth_rate", "return_on_equity", "claims_severity_index"
]

_PERCENT_LIKE = {"expense_ratio", "loss_ratio", "combined_ratio", "policyholder_dividend_ratio", "investment_yield_after_tax", "catastrophe_ratio"}


def make_distractor_rows() -> List[Tuple[str, str, List[Tuple[int, float]]]]:
    """Return a list of (name, unit, yearly_values) tuples."""
    rows = []
    rng = random.Random(42)  # Deterministic noise
    for metric in _DISTRACTOR_NAMES:
        unit = "%" if metric in _PERCENT_LIKE else "USD million"
        yearly_vals: List[Tuple[int, float]] = []
        for yr in (2002, 2003, 2004):
            base = rng.uniform(1.0, 10.0) if unit == "%" else rng.uniform(-100.0, 300.0)
            # Add a tiny deterministic year trend
            val = base + 0.5 * (yr - 2002)
            yearly_vals.append((yr, round(val, 2)))
        rows.append((metric, unit, yearly_vals))
    return rows

# --------------------------------------------------------------------
# Population logic ----------------------------------------------------
# --------------------------------------------------------------------

def populate_db(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(DB_SCHEMA)

    # Periods ---------------------------------------------------------
    periods = [
        ("FY", "Full Fiscal Year"),
        ("Q1", "First Quarter"),
        ("Q2", "Second Quarter"),
        ("Q3", "Third Quarter"),
        ("Q4", "Fourth Quarter"),
    ]
    cur.executemany("INSERT OR IGNORE INTO periods (code, full_name) VALUES (?, ?);", periods)

    # Target metric ---------------------------------------------------
    cur.execute("INSERT OR IGNORE INTO metrics (name, description) VALUES (?, ?);", (TARGET_METRIC_NAME, TARGET_DESCRIPTION))
    target_metric_id = cur.execute("SELECT id FROM metrics WHERE name = ?;", (TARGET_METRIC_NAME,)).fetchone()[0]

    # Insert FY rows for the target metric
    for yr, val in TARGET_VALUES:
        cur.execute(
            """
            INSERT OR REPLACE INTO yearly_values (metric_id, year, period_code, value, unit)
            VALUES (?, ?, 'FY', ?, ?)
            """,
            (target_metric_id, yr, val, TARGET_UNIT),
        )
        # Also insert quarterly distractors for the *same* metric to add noise
        for q in ("Q1", "Q2", "Q3", "Q4"):
            fake_val = val / 4 + random.uniform(-5, 5)  # spread around quarter
            cur.execute(
                """
                INSERT OR REPLACE INTO yearly_values (metric_id, year, period_code, value, unit)
                VALUES (?, ?, ?, ?, ?)
                """,
                (target_metric_id, yr, q, round(fake_val, 2), TARGET_UNIT),
            )

    # Distractor metrics ---------------------------------------------
    for name, unit, yearly_vals in make_distractor_rows():
        cur.execute("INSERT OR IGNORE INTO metrics (name, description) VALUES (?, ?);", (name, f"Synthetic metric {name}"))
        m_id = cur.execute("SELECT id FROM metrics WHERE name = ?;", (name,)).fetchone()[0]
        for yr, val in yearly_vals:
            cur.execute(
                """
                INSERT OR REPLACE INTO yearly_values (metric_id, year, period_code, value, unit)
                VALUES (?, ?, 'FY', ?, ?)
                """,
                (m_id, yr, val, unit),
            )
        # Insert quarterly noise as well
        for yr, _ in yearly_vals:
            for q in ("Q1", "Q2", "Q3", "Q4"):
                q_val = random.uniform(0.5, 1.5) * val if unit == "%" else random.uniform(0.2, 1.2) * val  # type: ignore[name-defined]
                cur.execute(
                    """
                    INSERT OR REPLACE INTO yearly_values (metric_id, year, period_code, value, unit)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (m_id, yr, q, round(q_val, 2), unit),
                )

    conn.commit()


# --------------------------------------------------------------------
# Entry point ---------------------------------------------------------
# --------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance SQLite database")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite DB will be stored")
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # Start fresh each time for reproducibility

    conn = sqlite3.connect(db_path)
    try:
        populate_db(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
