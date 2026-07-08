import argparse
import sqlite3
import os
from datetime import datetime
import random


# -----------------------------------------------------------------------------
# Helper functions for reproducible pseudo-random data where we build decoys
# -----------------------------------------------------------------------------

RNG = random.Random(42)  # deterministic RNG so that DB contents are stable


def _insert_many(cur, sql, rows):
    """Utility wrapper around executemany() with commit outside."""
    cur.executemany(sql, rows)


# -----------------------------------------------------------------------------
# Core generator logic
# -----------------------------------------------------------------------------

def create_augmented_database(db_path: str) -> None:
    """Create a more sophisticated SQLite database for the synthetic scenario.

    The schema is intentionally more elaborate (multiple related tables and a
    handful of distracting rows) so that a reasoning agent must discover the
    relevant records instead of trivially selecting the only two that exist.
    """
    # Start fresh each time the generator is invoked
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Table #1 – high-level snapshot balances (what we really need)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE tax_balance_snapshots (
            snapshot_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year     INTEGER      NOT NULL,
            balance_date    TEXT         NOT NULL,   -- free-form description
            amount_thousands INTEGER     NOT NULL    -- stored in thousands USD
        );
        """
    )

    # ------------------------------------------------------------------
    # Table #2 – optional breakdown of each snapshot (pure distraction)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE snapshot_components (
            component_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_id     INTEGER      NOT NULL,
            component_type  TEXT         NOT NULL,   -- e.g. opening, additions
            value_thousands INTEGER      NOT NULL,
            FOREIGN KEY (snapshot_id) REFERENCES tax_balance_snapshots(snapshot_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Table #3 – movement (additions / reductions) per fiscal year (decoys)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE tax_movement_entries (
            entry_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year     INTEGER      NOT NULL,
            description     TEXT         NOT NULL,
            value_thousands INTEGER      NOT NULL,
            sign            TEXT         NOT NULL    -- 'add' | 'reduce'
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate table #1 with BOTH relevant and irrelevant rows
    # ------------------------------------------------------------------
    snapshot_rows = [
        # Relevant opening/closing balances needed for the final answer
        (2007, "balance at June 1 2007", 3760),
        (2008, "balance at May 31 2008", 3713),

        # Extra 100% irrelevant (distracting) snapshots
        (2006, "balance at May 31 2006", 3900),
        (2007, "balance at December 31 2007", 3800),
        (2008, "balance at August 31 2008", 3700),
        (2009, "balance at May 31 2009", 3650),
    ]

    _insert_many(
        cur,
        """
        INSERT INTO tax_balance_snapshots (fiscal_year, balance_date, amount_thousands)
        VALUES (?, ?, ?);
        """,
        snapshot_rows,
    )

    # Retrieve the snapshot_id values we just generated (for component table)
    cur.execute("SELECT snapshot_id, amount_thousands FROM tax_balance_snapshots")
    id_amount_pairs = cur.fetchall()

    # ------------------------------------------------------------------
    # Populate table #2 – fabricate a simple breakdown for *every* snapshot
    # ------------------------------------------------------------------
    component_rows = []
    for snapshot_id, amount_thousands in id_amount_pairs:
        # Pretend the snapshot is broken down into 3 components that sum up
        # to the total amount. These are irrelevant for computing the answer.
        remaining = amount_thousands
        for comp_type in ["opening", "adjustments", "other"]:
            if comp_type == "other":
                value = remaining  # whatever is left so that components add up
            else:
                value = RNG.randint(0, remaining)
                remaining -= value
            component_rows.append((snapshot_id, comp_type, value))

    _insert_many(
        cur,
        """
        INSERT INTO snapshot_components (snapshot_id, component_type, value_thousands)
        VALUES (?, ?, ?);
        """,
        component_rows,
    )

    # ------------------------------------------------------------------
    # Populate table #3 – movement entries (based on scenario + random noise)
    # ------------------------------------------------------------------
    movement_rows = [
        # Realistic movements for fiscal 2008 (from the reconciliation table)
        (2008, "additions based on tax positions related to the current year", 93, "add"),
        (2008, "additions for tax positions of prior years", 50, "add"),
        (2008, "reductions for tax positions of prior years", 2014, "reduce"),
        (2008, "settlements with taxing authorities", 190, "reduce"),
    ]

    # Add some noisy movements for extra fiscal years
    for year in (2006, 2007, 2009):
        for _ in range(4):
            desc = f"random movement {RNG.randint(1000, 9999)}"
            val = RNG.randint(10, 500)
            sign = RNG.choice(["add", "reduce"])
            movement_rows.append((year, desc, val, sign))

    _insert_many(
        cur,
        """
        INSERT INTO tax_movement_entries (fiscal_year, description, value_thousands, sign)
        VALUES (?, ?, ?, ?);
        """,
        movement_rows,
    )

    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
