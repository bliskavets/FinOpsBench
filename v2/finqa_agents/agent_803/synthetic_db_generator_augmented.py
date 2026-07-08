import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Synthetic *augmented* finance database generator
# ---------------------------------------------------------------------------
# The goal of the augmented database is to introduce additional structure and
# noise around the small set of figures actually required to answer the target
# question (percent change in *average excluded* certificates of deposit –
# “CDS” – between 2013 and 2014).
#
# Compared with the minimal database, we now:
#   1. Split information out into a more verbose table (`financial_metrics`).
#   2. Add *irrelevant* rows for extra instruments/metrics/years as distractors.
#   3. Keep the key figures (6.87 billion and 2.50 billion) so that they remain
#      discoverable via a multi-hop tool path.
# ---------------------------------------------------------------------------


# ----------------------- helper: deterministic RNG -------------------------
RNG = random.Random(42)

def _rand_bil(lo: float, hi: float) -> float:
    """Return a random float in billions with two decimals for noise rows."""
    return round(RNG.uniform(lo, hi), 2)


# ----------------------- core generator logic ------------------------------

def build_augmented_database(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1️⃣  Schema ------------------------------------------------------------
    # All kinds of financial metrics (not only CDS) are stored in one big table
    # to force the agent to filter correctly.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS financial_metrics (
            metric_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            year           INTEGER  NOT NULL,
            instrument     TEXT     NOT NULL,   -- e.g., 'CDS', 'CommercialPaper'
            value_type     TEXT     NOT NULL,   -- e.g., 'average_excluded'
            amount_billion REAL     NOT NULL    -- stored in *billions* USD
        );
        """
    )

    # 2️⃣  Insert *relevant* CDS rows ---------------------------------------
    core_rows: List[Tuple[int, str, str, float]] = [
        # year, instrument, value_type, amount_billion
        (2013, "CDS", "average_excluded", 2.50),
        (2014, "CDS", "average_excluded", 6.87),
    ]

    # 3️⃣  Insert *distractor* rows -----------------------------------------
    # Populate other instruments (Commercial Paper, Repos), other value types
    # (average_included, period_end_excluded, etc.) and extra years to
    # lengthen the reasoning chain.

    instruments = ["CDS", "CommercialPaper", "Repos"]
    value_types = [
        "average_included",
        "period_end_excluded",
        "average_total",
        "quarterly_peak",
    ]

    distractor_rows: List[Tuple[int, str, str, float]] = []
    for year in range(2012, 2016):
        for instr in instruments:
            for v_type in value_types:
                # Skip if this would duplicate a *core* row
                if (year, instr, v_type) in [(r[0], r[1], r[2]) for r in core_rows]:
                    continue
                distractor_rows.append((year, instr, v_type, _rand_bil(1.0, 15.0)))

    # Combine and write
    all_rows = core_rows + distractor_rows
    cur.executemany(
        """
        INSERT INTO financial_metrics (year, instrument, value_type, amount_billion)
        VALUES (?, ?, ?, ?)
        """,
        all_rows,
    )

    conn.commit()
    conn.close()


# ----------------------- CLI entry-point -----------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default="synthetic_finance.db",
        help="Destination path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_augmented_database(args.output)
