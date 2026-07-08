import argparse
import sqlite3
import random
from pathlib import Path
from typing import Dict, List, Tuple

# ----------------------------
# Synthetic data definitions
# ----------------------------
# Annual revenue figures extracted from the scenario (in USD millions)
ANNUAL_REVENUE: Dict[Tuple[str, int], float] = {
    ("treasury services", 2003): 1927.0,
    ("investor services", 2003): 1449.0,
    ("institutional trust services", 2003): 928.0,
    ("other", 2003): -312.0,
    ("total treasury & securities services", 2003): 3992.0,

    ("treasury services", 2002): 1818.0,
    ("investor services", 2002): 1513.0,
    ("institutional trust services", 2002): 864.0,
    ("other", 2002): -303.0,
    ("total treasury & securities services", 2002): 3892.0,
}

# Extra noise segments (not relevant to the answer but make the DB larger)
EXTRA_SEGMENTS: List[str] = [
    "consumer banking",
    "asset management",
    "private banking",
    "commercial real estate",
]

# For extra segments we will fabricate random annual revenue figures
YEARS = [2002, 2003]
random.seed(42)  # Deterministic synthetic generation
for seg in EXTRA_SEGMENTS:
    for yr in YEARS:
        ANNUAL_REVENUE[(seg, yr)] = random.uniform(500.0, 5000.0)

# ----------------------------
# Helper functions
# ----------------------------

def split_into_quarters(total: float) -> List[float]:
    """Split an annual total into 4 random-ish quarters that sum (exactly) to the total."""
    # Generate 4 random positive numbers (they can include negatives if total is negative)
    # but we want the same sign distribution. We base magnitude on absolute value.
    if total == 0:
        return [0.0, 0.0, 0.0, 0.0]

    sign = 1.0 if total > 0 else -1.0
    base_numbers = [abs(random.gauss(mu=0.25, sigma=0.1)) for _ in range(4)]
    base_sum = sum(base_numbers)
    # Scale to match the absolute total value
    scaled = [sign * (num / base_sum) * abs(total) for num in base_numbers]

    # Correct rounding drift so that the sum exactly equals total (important for later tests)
    drift = total - sum(scaled)
    scaled[-1] += drift  # adjust last quarter
    return [round(x, 2) for x in scaled]


# ----------------------------
# Database creation logic
# ----------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Meta table for segments
    cur.execute(
        """
        CREATE TABLE segment (
            segment_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT UNIQUE NOT NULL,
            segment_type TEXT CHECK(segment_type IN ('business','group')) NOT NULL
        );
        """
    )

    # Quarterly revenue table
    cur.execute(
        """
        CREATE TABLE quarterly_revenue (
            segment_id    INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            quarter       INTEGER CHECK(quarter BETWEEN 1 AND 4) NOT NULL,
            revenue_mln   REAL NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segment(segment_id)
        );
        """
    )

    # Exchange rates table (noise – not needed for the task)
    cur.execute(
        """
        CREATE TABLE fx_rate (
            currency TEXT NOT NULL,
            year     INTEGER NOT NULL,
            rate_to_usd REAL NOT NULL,
            UNIQUE(currency, year)
        );
        """
    )

    conn.commit()


def insert_segments(conn: sqlite3.Connection, all_segments: List[Tuple[str, str]]):
    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO segment (name, segment_type) VALUES (?, ?);",
        all_segments,
    )
    conn.commit()


def get_segment_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT segment_id FROM segment WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Segment '{name}' not found in DB.")
    return int(row[0])


def populate_quarterly_revenue(conn: sqlite3.Connection):
    cur = conn.cursor()

    for (seg_name, yr), annual_total in ANNUAL_REVENUE.items():
        q_values = split_into_quarters(annual_total)
        seg_id = get_segment_id(conn, seg_name)
        for q_idx, q_val in enumerate(q_values, start=1):
            cur.execute(
                "INSERT INTO quarterly_revenue (segment_id, year, quarter, revenue_mln) "
                "VALUES (?,?,?,?);",
                (seg_id, yr, q_idx, q_val),
            )
    conn.commit()


def populate_fx_rates(conn: sqlite3.Connection):
    """Insert some dummy FX rates for extra complexity."""
    cur = conn.cursor()
    currencies = ["EUR", "GBP", "JPY", "CHF"]
    for yr in YEARS:
        for curr in currencies:
            rate = random.uniform(0.5, 1.5)
            cur.execute(
                "INSERT INTO fx_rate (currency, year, rate_to_usd) VALUES (?,?,?);",
                (curr, yr, round(rate, 4)),
            )
    conn.commit()


# ----------------------------
# Main DB generator entrypoint
# ----------------------------

def generate_database(db_path: Path):
    # If DB exists – remove to regenerate afresh
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)

    try:
        create_schema(conn)

        # Aggregate list of all segments with types
        core_segments = [
            ("treasury services", "business"),
            ("investor services", "business"),
            ("institutional trust services", "business"),
            ("other", "business"),
            ("total treasury & securities services", "group"),
        ]
        extra_segments = [(seg, "business") for seg in EXTRA_SEGMENTS]
        insert_segments(conn, core_segments + extra_segments)

        populate_quarterly_revenue(conn)
        populate_fx_rates(conn)
    finally:
        conn.close()


# ----------------------------
# CLI
# ----------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB for JPMorgan scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to SQLite database to create.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    generate_database(db_path)


if __name__ == "__main__":
    main()
