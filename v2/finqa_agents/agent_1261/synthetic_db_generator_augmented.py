import argparse
import os
import sqlite3
from random import uniform, randint

"""
Augmented Synthetic Database Generator
--------------------------------------
Creates a significantly richer SQLite database than the minimal one that was
sufficient for the basic environment.  The aim is to increase the number of
hops an agent has to perform and to introduce plausible-but-irrelevant data in
order to increase the overall reasoning difficulty.

Schema (all amounts are stored in billions):

1. pools
   - pool_id  INTEGER  PRIMARY KEY AUTOINCREMENT
   - name     TEXT     UNIQUE          e.g. "Prime Mortgage and Option ARM"
   - category TEXT                     e.g. "mortgage", "auto", "credit_card"

2. allowance_financials
   - pool_id           INTEGER  REFERENCES pools(pool_id)
   - allowance_billion REAL

3. carrying_financials
   - pool_id            INTEGER  REFERENCES pools(pool_id)
   - carrying_billion   REAL

4. other_pool_metrics   (DECORATIVE / RED-HERRING)
   - pool_id            INTEGER  REFERENCES pools(pool_id)
   - metric_name        TEXT
   - metric_value       REAL

Only the combination of information stored for the pool **"Prime Mortgage and
Option ARM"** is relevant for the correct answer.
"""

RELEVANT_POOL = "Prime Mortgage and Option ARM"

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _random_billion(low: float, high: float) -> float:
    """Return a random float rounded to one decimal place in the given range."""
    return round(uniform(low, high), 1)


def _populate_irrelevant_pools(cur):
    """Insert a handful of pools that are *not* relevant to the answer."""
    dummy_pools = [
        ("Subprime Mortgage", "mortgage"),
        ("Auto Loans", "consumer"),
        ("Credit Card Loans", "consumer"),
        ("Student Loans", "consumer"),
        ("Commercial Real-Estate", "commercial"),
    ]

    for name, category in dummy_pools:
        cur.execute("INSERT INTO pools (name, category) VALUES (?, ?);", (name, category))
        pool_id = cur.lastrowid

        # Random allowance/carrying values meant to look realistic yet irrelevant
        allowance = _random_billion(0.5, 7.0)
        carrying = allowance * uniform(10, 60)  # random gearing ratio

        cur.execute(
            "INSERT INTO allowance_financials (pool_id, allowance_billion) VALUES (?, ?);",
            (pool_id, allowance),
        )
        cur.execute(
            "INSERT INTO carrying_financials (pool_id, carrying_billion) VALUES (?, ?);",
            (pool_id, carrying),
        )

        # sprinkle some decorative metrics
        for _ in range(randint(1, 4)):
            metric_name = f"metric_{randint(100,999)}"
            metric_value = _random_billion(0.1, 15.0)
            cur.execute(
                "INSERT INTO other_pool_metrics (pool_id, metric_name, metric_value) VALUES (?, ?, ?);",
                (pool_id, metric_name, metric_value),
            )


def _populate_relevant_pool(cur):
    """Insert the single pool that actually matters for the task."""
    cur.execute(
        "INSERT INTO pools (name, category) VALUES (?, ?);",
        (RELEVANT_POOL, "mortgage"),
    )
    pool_id = cur.lastrowid

    # Ground-truth numeric values extracted from the scenario description
    allowance = 1.6   # $1.6 billion
    carrying  = 47.2  # $47.2 billion

    cur.execute(
        "INSERT INTO allowance_financials (pool_id, allowance_billion) VALUES (?, ?);",
        (pool_id, allowance),
    )
    cur.execute(
        "INSERT INTO carrying_financials (pool_id, carrying_billion) VALUES (?, ?);",
        (pool_id, carrying),
    )

    # Some extra unrelated metrics for this pool as well (noise)
    cur.execute(
        "INSERT INTO other_pool_metrics (pool_id, metric_name, metric_value) VALUES (?, ?, ?);",
        (pool_id, "average_default_rate", 3.2),
    )


# ---------------------------------------------------------------------------
# Main DB creation entry-point
# ---------------------------------------------------------------------------

def create_augmented_db(db_path: str):
    # Ensure idempotency for repeated executions
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create schema
    cur.execute(
        """
        CREATE TABLE pools (
            pool_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT UNIQUE NOT NULL,
            category TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE allowance_financials (
            pool_id           INTEGER NOT NULL,
            allowance_billion REAL    NOT NULL,
            FOREIGN KEY (pool_id) REFERENCES pools(pool_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE carrying_financials (
            pool_id           INTEGER NOT NULL,
            carrying_billion  REAL    NOT NULL,
            FOREIGN KEY (pool_id) REFERENCES pools(pool_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE other_pool_metrics (
            pool_id     INTEGER NOT NULL,
            metric_name TEXT    NOT NULL,
            metric_value REAL   NOT NULL,
            FOREIGN KEY (pool_id) REFERENCES pools(pool_id)
        );
        """
    )

    # Populate tables
    _populate_relevant_pool(cur)
    _populate_irrelevant_pools(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Build the augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite DB (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()