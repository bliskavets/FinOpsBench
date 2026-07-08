import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# -------------------------------------------------------------
# Synthetic data definitions  ---------------------------------
# -------------------------------------------------------------

SEGMENTS = [
    "Space Systems",
    "Aeronautics",
    "Missiles & Fire Control",
    "Rotary & Mission Systems",
]

YEARS = list(range(2012, 2019))  # a wider window to inject more irrelevant rows

# Canonical (true) Space-Systems operating-profit values that matter for the task
TRUE_SPACE_SYSTEMS_OP: Dict[int, int] = {
    2016: 1289,
    2015: 1171,
    2014: 1187,
}

# Other metrics we will store for noise / realism
METRICS = [
    "operating_profit",
    "net_sales",
    "operating_margin",
    "backlog_end_year",
]

# -------------------------------------------------------------
# Helper routines ---------------------------------------------
# -------------------------------------------------------------

def _random_financial_value(metric: str) -> float:
    """Return a random but plausible financial value for metrics we do *not* care about."""
    if metric == "operating_profit":
        return random.randint(600, 3000)
    if metric == "net_sales":
        return random.randint(5000, 20000)
    if metric == "operating_margin":
        return round(random.uniform(8.0, 18.0), 1)
    if metric == "backlog_end_year":
        return random.randint(10000, 40000)
    # Fallback
    return random.random() * 1000


def build_database(db_path: Path):
    if db_path.exists():
        db_path.unlink()  # always start clean so repeated invocations remain deterministic

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema: 3 tables so that reaching the answer requires JOINs.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE segments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE financial_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id INTEGER NOT NULL,
            year_id INTEGER NOT NULL,
            metric_name TEXT NOT NULL,
            metric_value REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id),
            FOREIGN KEY (year_id) REFERENCES years(id)
        );
        """
    )

    # Populate segments & years tables ---------------------------------
    cur.executemany("INSERT INTO segments(name) VALUES (?)", [(s,) for s in SEGMENTS])
    cur.executemany("INSERT INTO years(fiscal_year) VALUES (?)", [(y,) for y in YEARS])

    # Helper maps for FK look-ups
    cur.execute("SELECT id, name FROM segments")
    seg_map: Dict[str, int] = {name: sid for sid, name in cur.fetchall()}

    cur.execute("SELECT id, fiscal_year FROM years")
    year_map: Dict[int, int] = {yr: yid for yid, yr in cur.fetchall()}

    # ------------------------------------------------------------------
    # Insert metric rows
    # ------------------------------------------------------------------
    metric_rows: List[Tuple[int, int, str, float]] = []

    for segment in SEGMENTS:
        for year in YEARS:
            for metric in METRICS:
                # Determine the correct value or a random noise value
                if (
                    segment == "Space Systems"
                    and metric == "operating_profit"
                    and year in TRUE_SPACE_SYSTEMS_OP
                ):
                    value = TRUE_SPACE_SYSTEMS_OP[year]
                else:
                    # intentionally create realistic but *incorrect* / irrelevant values
                    if metric == "operating_profit":
                        # Space Systems for years outside 2014-2016 get other numbers too
                        # so agent cannot simply select first occurrence.
                        # Use deterministic pseudo-random based on year+segment hash for consistency
                        random.seed(hash((segment, year, metric)))
                    value = _random_financial_value(metric)

                metric_rows.append(
                    (
                        seg_map[segment],
                        year_map[year],
                        metric,
                        value,
                    )
                )

    cur.executemany(
        """
        INSERT INTO financial_metrics (segment_id, year_id, metric_name, metric_value)
        VALUES (?, ?, ?, ?)
        """,
        metric_rows,
    )

    conn.commit()
    conn.close()


# -------------------------------------------------------------
# Entry-point --------------------------------------------------
# -------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database should be written",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    build_database(db_path)
    print(f"Augmented synthetic finance database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
