import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py – *fixed version*
----------------------------------------------------
This **augmented** database generator expands the single-table layout that was
introduced in *synthetic_db_generator.py* into a small, relational schema.  The
schema purposefully scatters the pieces of information that are needed to
solve the task so that an agent has to perform several hops instead of a single
lookup.

The previous attempt failed when the database file already existed and
contained the old, simple `repurchase_stats` table (without the new `period_id`
column).  To guarantee idempotence we now **drop any pre-existing tables** that
might clash with the new schema before we (re-)create it from scratch.
"""

###############################################################################
# Schema helpers
###############################################################################

def _drop_legacy_tables(cur: sqlite3.Cursor) -> None:
    """Remove outdated versions of tables created by previous generators.

    The old *simple* generator used a single table called `repurchase_stats`
    without foreign keys.  We drop it – and any other tables that are part of
    the augmented layout – before creating the fresh schema.  Dropping is done
    in *reverse* dependency order to satisfy foreign-key constraints.
    """
    tables = [
        "noise_irrelevant_quarterly_targets",
        "plan_meta",
        "repurchase_stats",
        "periods",
    ]
    for tbl in tables:
        cur.execute(f"DROP TABLE IF EXISTS {tbl}")


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()

    # Wipe any legacy / incompatible tables first --------------------------
    _drop_legacy_tables(cur)

    # ---------------------------------------------------------------------
    # periods
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE periods (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            period_name   TEXT  NOT NULL,
            period_type   TEXT  NOT NULL CHECK (period_type IN ('monthly','quarterly')),
            year          INTEGER NOT NULL,
            month_number  INTEGER,           -- 1–12 for monthly rows, NULL otherwise
            quarter_label TEXT               -- "first", "second", … for quarter rows
        )
        """
    )

    # ---------------------------------------------------------------------
    # repurchase_stats (FK → periods)
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE repurchase_stats (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id        INTEGER NOT NULL,
            shares_purchased INTEGER NOT NULL,
            average_price    REAL,
            FOREIGN KEY(period_id) REFERENCES periods(id)
        )
        """
    )

    # ---------------------------------------------------------------------
    # plan_meta (additional facts; FK → periods)
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE plan_meta (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            period_id           INTEGER NOT NULL,
            plan_shares         INTEGER,
            remaining_authority REAL,
            FOREIGN KEY(period_id) REFERENCES periods(id)
        )
        """
    )

    # ---------------------------------------------------------------------
    # noise_irrelevant_quarterly_targets (decoy)
    # ---------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE noise_irrelevant_quarterly_targets (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            quarter_id INTEGER NOT NULL,
            bogus_kpi  REAL,
            FOREIGN KEY(quarter_id) REFERENCES periods(id)
        )
        """
    )

    conn.commit()

###############################################################################
# Data population helpers
###############################################################################

def _insert_period(cur: sqlite3.Cursor, *, name: str, ptype: str, year: int,
                   month_no: int | None = None, quarter: str | None = None) -> int:
    """Insert a row into `periods` and return its primary-key id."""
    cur.execute(
        """
        INSERT INTO periods (period_name, period_type, year, month_number, quarter_label)
        VALUES (?,?,?,?,?)
        """,
        (name, ptype, year, month_no, quarter),
    )
    return cur.lastrowid


def populate_base_data(conn: sqlite3.Connection) -> None:
    """Insert the *real* 2010 data that are relevant for the question."""
    cur = conn.cursor()

    # ----------------------------------------------------
    # Monthly rows: October, November, December 2010
    # ----------------------------------------------------
    monthly_rows = [
        ("october 2010",  2010, 10, 722_890, 50.76, 722_890, 369.1),
        ("november 2010", 2010, 11, 400_692, 51.81, 400_692, 348.3),
        ("december 2010", 2010, 12, 337_100, 50.89, 337_100, 331.1),
    ]

    for name, year, month_no, shares, avg_px, plan_sh, remain_auth in monthly_rows:
        pid = _insert_period(cur, name=name, ptype="monthly", year=year, month_no=month_no)
        cur.execute(
            """
            INSERT INTO repurchase_stats (period_id, shares_purchased, average_price)
            VALUES (?,?,?)
            """,
            (pid, shares, avg_px),
        )
        cur.execute(
            """
            INSERT INTO plan_meta (period_id, plan_shares, remaining_authority)
            VALUES (?,?,?)
            """,
            (pid, plan_sh, remain_auth),
        )

    # ----------------------------------------------------
    # Quarterly aggregate: *total fourth quarter 2010*
    # ----------------------------------------------------
    q4_name = "total fourth quarter 2010"
    q4_pid = _insert_period(cur, name=q4_name, ptype="quarterly", year=2010, quarter="fourth")
    cur.execute(
        """
        INSERT INTO repurchase_stats (period_id, shares_purchased, average_price)
        VALUES (?,?,?)
        """,
        (q4_pid, 1_460_682, 51.08),
    )
    cur.execute(
        """
        INSERT INTO plan_meta (period_id, plan_shares, remaining_authority)
        VALUES (?,?,?)
        """,
        (q4_pid, 1_460_682, 331.1),
    )

    conn.commit()


def populate_decoy_data(conn: sqlite3.Connection, *, years: list[int]) -> None:
    """Populate believable – but irrelevant – data for the supplied *years*."""
    cur = conn.cursor()

    month_meta = [
        ("january", 1), ("february", 2), ("march", 3),
        ("april", 4), ("may", 5), ("june", 6),
        ("july", 7), ("august", 8), ("september", 9),
        ("october", 10), ("november", 11), ("december", 12),
    ]
    quarter_map = {1: "first", 2: "first", 3: "first",
                   4: "second", 5: "second", 6: "second",
                   7: "third", 8: "third", 9: "third",
                   10: "fourth", 11: "fourth", 12: "fourth"}

    for yr in years:
        quarterly_totals: dict[str, int] = {"first": 0, "second": 0, "third": 0, "fourth": 0}

        # Insert monthly decoys
        for m_name, m_no in month_meta:
            shares = random.randint(200_000, 900_000)
            avg_px = round(random.uniform(30, 60), 2)
            remain_auth = round(random.uniform(250, 500), 1)

            p_label = f"{m_name} {yr}"
            pid = _insert_period(cur, name=p_label, ptype="monthly", year=yr, month_no=m_no)

            cur.execute(
                """
                INSERT INTO repurchase_stats (period_id, shares_purchased, average_price)
                VALUES (?,?,?)
                """,
                (pid, shares, avg_px),
            )
            cur.execute(
                """
                INSERT INTO plan_meta (period_id, plan_shares, remaining_authority)
                VALUES (?,?,?)
                """,
                (pid, shares, remain_auth),
            )

            quarterly_totals[quarter_map[m_no]] += shares

        # Insert quarterly decoys
        for q_label, q_total in quarterly_totals.items():
            q_name = f"total {q_label} quarter {yr}"
            q_pid = _insert_period(cur, name=q_name, ptype="quarterly", year=yr, quarter=q_label)

            cur.execute(
                """
                INSERT INTO repurchase_stats (period_id, shares_purchased, average_price)
                VALUES (?, ?, NULL)
                """,
                (q_pid, q_total),
            )
            cur.execute(
                """
                INSERT INTO plan_meta (period_id, plan_shares, remaining_authority)
                VALUES (?, ?, NULL)
                """,
                (q_pid, q_total),
            )
            # Insert bogus KPI into the decoy table
            cur.execute(
                """
                INSERT INTO noise_irrelevant_quarterly_targets (quarter_id, bogus_kpi)
                VALUES (?, ?)
                """,
                (q_pid, round(random.uniform(0.0, 1.0), 4)),
            )

    conn.commit()

###############################################################################
# Main CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Generate the *augmented* synthetic SQLite DB."""

    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be stored (existing file will be overwritten).",
    )
    args = parser.parse_args()

    # Ensure directory exists
    Path(args.output).expanduser().parent.mkdir(parents=True, exist_ok=True)

    # Open connection – we simply *overwrite* the file by recreating all tables
    conn = sqlite3.connect(args.output)
    try:
        # Enforce foreign-key constraints in SQLite
        conn.execute("PRAGMA foreign_keys = ON")

        create_schema(conn)
        populate_base_data(conn)
        populate_decoy_data(conn, years=[2009, 2011])  # add distractors
    finally:
        conn.close()


if __name__ == "__main__":
    main()
