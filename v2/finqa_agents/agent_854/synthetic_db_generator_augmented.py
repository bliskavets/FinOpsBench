import argparse
import sqlite3
import os
from datetime import date


###############################################################################
#  Synthetic DB Generator (Augmented Version – *fixed*)                       #
###############################################################################
# The previous iteration raised an IntegrityError because we attempted to     #
# insert `None` into the `share_metrics.shares` column even though that field #
# had a NOT-NULL constraint.  We now make the column nullable (most faithful  #
# to real-world filings where some metrics are simply not disclosed).         #
###############################################################################

DB_DEFAULT_PATH = "synthetic_finance.db"


def create_schema(cur: sqlite3.Cursor):
    """Create all tables needed for the richer schema (NULLs allowed)."""

    # Ensure idempotency – drop old objects first
    cur.executescript(
        """
        DROP TABLE IF EXISTS plan_aliases;
        DROP TABLE IF EXISTS share_metrics;
        DROP TABLE IF EXISTS plans;
        """
    )

    # ------------------------------------------------------------------
    # Master table: plans
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE plans (
            plan_id        INTEGER PRIMARY KEY,
            plan_name      TEXT    UNIQUE NOT NULL,
            inception_year INTEGER,
            plan_category  TEXT
        )
        """
    )

    # ------------------------------------------------------------------
    # Metrics table (shares may legitimately be NULL)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE share_metrics (
            metric_id    INTEGER PRIMARY KEY,
            plan_id      INTEGER        NOT NULL,
            metric_type  TEXT           NOT NULL,   -- e.g. 'outstanding'
            shares       INTEGER,                  --  ←  Nullable now
            as_of_date   TEXT           NOT NULL,  -- ISO date YYYY-MM-DD
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Alias indirection table (pure distraction)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE plan_aliases (
            alias_id INTEGER PRIMARY KEY,
            plan_id  INTEGER NOT NULL,
            alias    TEXT    UNIQUE NOT NULL,
            FOREIGN KEY(plan_id) REFERENCES plans(plan_id)
        )
        """
    )


def seed_data(cur: sqlite3.Cursor):
    """Populate the schema with data consistent with the disclosure."""

    # ------------------------- plans ----------------------------------
    plans = [
        (1, "2009 global incentive plan", 2009, "equity"),
        (2, "2004 stock incentive plan", 2004, "equity"),
        (3, "2013 phantom share plan",   2013, "phantom"),  # distraction
    ]
    cur.executemany(
        "INSERT INTO plans (plan_id, plan_name, inception_year, plan_category) VALUES (?, ?, ?, ?)",
        plans,
    )

    # --------------------- time-series metrics -------------------------
    metrics = [
        # plan_id, metric_type, shares,       as_of_date
        (1, "outstanding", 2_400_000, "2010-06-30"),
        (1, "outstanding", 2_530_454, "2010-12-31"),  # final
        (1, "available",   2_200_000, "2010-12-31"),

        (2, "outstanding", 5_800_000, "2010-06-30"),
        (2, "outstanding", 5_923_147, "2010-12-31"),  # final
        (2, "available",         NULL, "2010-12-31"),  # disclosure absent

        (3, "outstanding", 0,          "2010-12-31"),  # phantom plan
        (3, "available",   1_000_000, "2010-12-31"),
    ]
    # SQLite's executemany cannot handle the Python keyword `NULL`; use None
    metrics = [tuple(None if x is NULL_PLACEHOLDER else x for x in row)  # noqa
               for row in metrics]


def _insert_metrics(cur: sqlite3.Cursor):
    """Helper because we need to convert the pseudo-NULL markers."""
    NULL_PLACEHOLDER = object()  # local sentinel

    raw_metrics = [
        # plan_id, metric_type, shares, as_of_date (use our sentinel for NULL)
        (1, "outstanding", 2_400_000, "2010-06-30"),
        (1, "outstanding", 2_530_454, "2010-12-31"),
        (1, "available",   2_200_000, "2010-12-31"),

        (2, "outstanding", 5_800_000, "2010-06-30"),
        (2, "outstanding", 5_923_147, "2010-12-31"),
        (2, "available",   NULL_PLACEHOLDER, "2010-12-31"),  # ← missing

        (3, "outstanding", 0,          "2010-12-31"),
        (3, "available",   1_000_000, "2010-12-31"),
    ]

    processed = [
        tuple(None if val is NULL_PLACEHOLDER else val for val in row)
        for row in raw_metrics
    ]

    cur.executemany(
        "INSERT INTO share_metrics (plan_id, metric_type, shares, as_of_date) VALUES (?, ?, ?, ?)",
        processed,
    )

    # ----------------------- aliases (for noise) -----------------------
    aliases = [
        (1, 1, "GIP 2009"),
        (2, 2, "SIP 2004"),
    ]
    cur.executemany(
        "INSERT INTO plan_aliases (alias_id, plan_id, alias) VALUES (?, ?, ?)",
        aliases,
    )


def seed_data(cur: sqlite3.Cursor):
    """Seed plans, metrics, and aliases."""

    # Insert plans first
    plans = [
        (1, "2009 global incentive plan", 2009, "equity"),
        (2, "2004 stock incentive plan", 2004, "equity"),
        (3, "2013 phantom share plan",   2013, "phantom"),
    ]
    cur.executemany(
        "INSERT INTO plans (plan_id, plan_name, inception_year, plan_category) VALUES (?, ?, ?, ?)",
        plans,
    )

    # Insert metrics (with nullable shares)
    _insert_metrics(cur)

    # Insert aliases
    aliases = [
        (1, 1, "GIP 2009"),
        (2, 2, "SIP 2004"),
    ]
    cur.executemany(
        "INSERT INTO plan_aliases (alias_id, plan_id, alias) VALUES (?, ?, ?)",
        aliases,
    )


def create_database(db_path: str = DB_DEFAULT_PATH):
    """Create or overwrite the SQLite DB at *db_path*."""
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        create_schema(cur)
        seed_data(cur)
        conn.commit()


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance DB.")
    parser.add_argument("--output", default=DB_DEFAULT_PATH, help="Destination path for the SQLite database")
    args = parser.parse_args()

    create_database(args.output)
    print(f"[synthetic_db_generator_augmented] Database successfully written to {args.output}")


if __name__ == "__main__":
    main()
