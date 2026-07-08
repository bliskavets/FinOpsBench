import argparse
import os
import sqlite3
import random
from typing import List, Tuple

"""
This *augmented* DB generator builds a noticeably more complex schema than the
baseline version.  Financial data are split by business segments and stored in
an EAV-style table, forcing an agent to:
  • Identify the correct segment ("Consolidated")
  • Pick the required metrics ("net_income" & "income_tax_expense")
  • Aggregate / select the correct rows for the target year (2013)
Additional noise is introduced through extra segments, years and metrics that
are irrelevant for the final answer but increase the search space.
"""

DB_DEFAULT_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper routines
# ---------------------------------------------------------------------------

def _exec_script(cur: sqlite3.Cursor, script: str):
    """Execute a multi-statement SQL script (stripping comments)."""
    cur.executescript("\n".join([line for line in script.splitlines() if not line.strip().startswith("--")]))


def _insert_rows(cur: sqlite3.Cursor, table: str, columns: List[str], rows: List[Tuple]):
    placeholders = ",".join(["?"] * len(columns))
    col_list = ",".join(columns)
    cur.executemany(f"INSERT INTO {table} ({col_list}) VALUES ({placeholders});", rows)


# ---------------------------------------------------------------------------
# Core DB builder
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str = DB_DEFAULT_PATH):
    # Remove old DB if it exists to guarantee determinism when re-running the script
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # -------------------------------------------------------------------
    # Schema definition
    # -------------------------------------------------------------------
    schema_sql = """
    PRAGMA foreign_keys = ON;

    CREATE TABLE segments (
        segment_id   INTEGER PRIMARY KEY,
        segment_name TEXT NOT NULL UNIQUE
    );

    /*
      An EAV-style table storing metric values *per segment* *per year*.
      Primary key prevents duplicate metric entries.
    */
    CREATE TABLE segment_financials (
        year        INTEGER NOT NULL,
        segment_id  INTEGER NOT NULL,
        metric      TEXT    NOT NULL,
        amount      REAL    NOT NULL,      -- stored in millions
        PRIMARY KEY (year, segment_id, metric),
        FOREIGN KEY (segment_id) REFERENCES segments(segment_id)
    );
    """
    _exec_script(cur, schema_sql)

    # -------------------------------------------------------------------
    # Populate dimension table: segments
    # -------------------------------------------------------------------
    segments = [
        (0, "Consolidated"),
        (1, "North America"),
        (2, "Europe"),
        (3, "Asia"),
        (4, "LatAm"),
    ]
    _insert_rows(cur, "segments", ["segment_id", "segment_name"], segments)

    # -------------------------------------------------------------------
    # Helper to fabricate random numbers for noise segments
    # -------------------------------------------------------------------
    def rnd(base: float, pct: float = 0.3):
        """Perturb `base` up/down by ±pct."""
        jitter = base * pct
        return round(random.uniform(base - jitter, base + jitter), 1)

    # -------------------------------------------------------------------
    # Metric payload for the *Consolidated* segment (truthful rows)
    # -------------------------------------------------------------------
    consolidated_metrics = {
        # year: (net_income, income_tax_expense)
        2009: (-373.4, -87.8),
        2010: (-29.2, -7.8),
        2011: (17.1, 11.2),
        2012: (119.0, 67.1),
        2013: (132.8, 62.7),
    }

    fin_rows = []
    for yr, (ni, tax) in consolidated_metrics.items():
        fin_rows.append((yr, 0, "net_income", ni))
        fin_rows.append((yr, 0, "income_tax_expense", tax))

    # -------------------------------------------------------------------
    # Add *noise* rows for each non-consolidated segment
    # -------------------------------------------------------------------
    extra_metrics = [
        "depreciation", "interest_expense", "ebitda", "capex",
        "revenue", "operating_income",
    ]

    for seg_id in range(1, 5):  # segments 1-4
        for yr in range(2008, 2015):
            # Generate the two primary metrics but with different numbers so that
            # a careless agent may pick the wrong rows.
            base_net = random.uniform(-100, 300)
            base_tax = base_net * random.uniform(0.1, 0.4)
            fin_rows.append((yr, seg_id, "net_income", round(base_net, 1)))
            fin_rows.append((yr, seg_id, "income_tax_expense", round(base_tax, 1)))

            # Populate other noisy metrics
            for m in extra_metrics:
                fin_rows.append((yr, seg_id, m, rnd(100)))

    # -------------------------------------------------------------------
    # Insert all financial rows in one batch
    # -------------------------------------------------------------------
    _insert_rows(cur, "segment_financials", ["year", "segment_id", "metric", "amount"], fin_rows)

    # Helpful indices to speed up look-ups (esp. for agentic searches)
    cur.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_fin_seg   ON segment_financials(segment_id);
        CREATE INDEX IF NOT EXISTS idx_fin_year  ON segment_financials(year);
        CREATE INDEX IF NOT EXISTS idx_fin_metr  ON segment_financials(metric);
        """
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB for the task.")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="SQLite DB output path.")
    args = parser.parse_args()

    create_augmented_db(args.output)
    print(f"Augmented synthetic DB written to {args.output}")


if __name__ == "__main__":
    main()
