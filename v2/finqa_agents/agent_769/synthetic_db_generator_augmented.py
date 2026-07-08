import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
Augmented synthetic-database generator  –  Catastrophe-loss scenario
-------------------------------------------------------------------
This script builds a **richer, multi-table** SQLite database that models
catastrophe events, their types and the derived annual aggregates.  The goal
is to make the retrieval path for the target answer (accumulated pre-tax
losses 2010-2013) longer and therefore more challenging for an agent.

Schema overview
===============
1. event_types(id PK, name UNIQUE)
2. events(id PK, year, event_name, event_type_id FK, gross_loss_millions)
3. annual_losses(year PK, pre_tax_loss_millions)  – populated from events that
   belong to the event type *Natural Catastrophe* (id=1).

We deliberately insert **noise events** of a different type ("Operational
Error") so that naïve summations over all events lead to wrong answers.
"""

# ---------------------------------------------------------------------------
# Hard-coded synthetic data (losses in millions of USD)
# ---------------------------------------------------------------------------

NAT_CAT_EVENTS: List[Tuple[int, str, float]] = [
    # (year, event_name, gross_loss_millions)
    (2010, "Hurricane Alex", 200.0),
    (2010, "Chile Earthquake", 150.5),
    (2010, "Pakistan Floods", 220.6),

    (2011, "Japan Tsunami", 700.2),
    (2011, "Hurricane Irene", 140.0),
    (2011, "Thailand Floods", 310.2),
    (2011, "NZ Earthquake", 150.0),

    (2012, "Hurricane Sandy", 300.0),
    (2012, "Italy Earthquake", 110.0),

    (2013, "European Floods", 95.0),
    (2013, "Typhoon Haiyan", 85.0),
    (2013, "Oklahoma Tornado", 15.0),

    (2014, "California Wildfires", 40.0),
    (2014, "Iceland Volcano", 22.2),
]

# Additional non-catastrophe noise events (should NOT contribute to aggregates)
NOISE_EVENTS: List[Tuple[int, str, float]] = [
    (2010, "Data-centre Outage", 4.1),
    (2011, "Trading System Bug", 6.3),
    (2012, "Cyber Intrusion", 8.0),
    (2013, "Payment Glitch", 3.2),
    (2014, "Accounting Error", 2.7),
]

# Pre-tax annual totals expected from the scenario (only nat-cat events)
EXPECTED_ANNUAL_TOTALS = {
    2010: 571.1,
    2011: 1300.4,
    2012: 410.0,
    2013: 195.0,
    2014: 62.2,
}

# ---------------------------------------------------------------------------
# Generator implementation
# ---------------------------------------------------------------------------

def generate_augmented_db(db_path: Path) -> None:
    """Create a fresh SQLite database with the augmented schema and data."""
    if db_path.exists():
        db_path.unlink()  # ensure reproducibility

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1) event_types ---------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE event_types (
            id   INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        );
        """
    )
    cur.executemany(
        "INSERT INTO event_types(id, name) VALUES (?, ?);",
        [
            (1, "Natural Catastrophe"),
            (2, "Operational Error"),  # noise / distraction
        ],
    )

    # 2) events --------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE events (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            year                INTEGER NOT NULL,
            event_name          TEXT    NOT NULL,
            event_type_id       INTEGER NOT NULL,
            gross_loss_millions REAL    NOT NULL,
            FOREIGN KEY (event_type_id) REFERENCES event_types(id)
        );
        """
    )

    # Insert catastrophe events (type_id = 1)
    cat_rows = [(yr, name, 1, loss) for yr, name, loss in NAT_CAT_EVENTS]

    # Insert noise events (type_id = 2)
    noise_rows = [(yr, name, 2, loss) for yr, name, loss in NOISE_EVENTS]

    cur.executemany(
        "INSERT INTO events(year, event_name, event_type_id, gross_loss_millions) "
        "VALUES (?, ?, ?, ?);",
        cat_rows + noise_rows,
    )

    # 3) annual_losses -------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE annual_losses (
            year INTEGER PRIMARY KEY,
            pre_tax_loss_millions REAL NOT NULL
        );
        """
    )

    # Compute totals from catastrophe events inside the DB (added robustness)
    for year, expected_total in EXPECTED_ANNUAL_TOTALS.items():
        cur.execute(
            """
            SELECT ROUND(SUM(gross_loss_millions), 1)
            FROM   events
            WHERE  year = ? AND event_type_id = 1;
            """,
            (year,),
        )
        (calculated_total,) = cur.fetchone()
        # Sanity check – keep generator honest
        if abs(calculated_total - expected_total) > 0.05:
            raise ValueError(
                f"Computed total {calculated_total} for {year} does not match expected {expected_total}"
            )
        cur.execute(
            "INSERT INTO annual_losses(year, pre_tax_loss_millions) VALUES (?, ?);",
            (year, expected_total),
        )

    # Helpful index for faster agent queries (not strictly required)
    cur.execute("CREATE INDEX idx_events_year_type ON events(year, event_type_id);")

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic_finance.db for catastrophe-loss scenario"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Where to place the generated SQLite database",
    )
    args = parser.parse_args()

    generate_augmented_db(Path(args.output))


if __name__ == "__main__":
    main()
