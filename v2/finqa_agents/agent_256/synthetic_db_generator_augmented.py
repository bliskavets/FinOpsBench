import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Synthetic DB generator (augmented version) – *FIXED*
# ---------------------------------------------------------------------------
# The previous attempt failed with a UNIQUE-constraint violation on the
# `metric_groups.name` column because two distractor metrics shared the same
# 6-character prefix, and we naïvely tried to insert duplicate group names.
#
# This version introduces a tiny helper `get_or_create_group()` that guarantees
# uniqueness by looking up an existing row before inserting a new one.  The rest
# of the logic is unchanged.
# ---------------------------------------------------------------------------

def _exec(cur: sqlite3.Cursor, stmt: str, params: Tuple = ()):  # tiny helper
    cur.execute(stmt, params)


def _create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # drop existing tables so that re-running the generator is idempotent
    tables = [
        "group_membership",
        "metric_groups",
        "metric_changes",
        "metric_values",
        "metric_aliases",
        "metrics",
    ]
    for t in tables:
        _exec(cur, f"DROP TABLE IF EXISTS {t}")

    # canonical list of metrics
    _exec(
        cur,
        """
        CREATE TABLE metrics (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            canonical_name TEXT UNIQUE NOT NULL
        )
        """,
    )

    # aliases – allows the agent to work from various textual references
    _exec(
        cur,
        """
        CREATE TABLE metric_aliases (
            alias      TEXT UNIQUE NOT NULL,
            metric_id  INTEGER      NOT NULL,
            FOREIGN KEY(metric_id) REFERENCES metrics(id)
        )
        """,
    )

    # absolute yearly amounts (e.g. "$ 22.1" for 2007)
    _exec(
        cur,
        """
        CREATE TABLE metric_values (
            metric_id INTEGER NOT NULL,
            year      INTEGER NOT NULL,
            amount    REAL    NOT NULL,
            PRIMARY KEY(metric_id, year),
            FOREIGN KEY(metric_id) REFERENCES metrics(id)
        )
        """,
    )

    # changes between two years – includes the half-percentage number that
    # appears in parentheses inside the original disclosure.
    _exec(
        cur,
        """
        CREATE TABLE metric_changes (
            metric_id            INTEGER NOT NULL,
            year_from            INTEGER NOT NULL,
            year_to              INTEGER NOT NULL,
            dollar_change        REAL    NOT NULL,
            half_percent_change  REAL    NOT NULL,
            PRIMARY KEY(metric_id, year_from, year_to),
            FOREIGN KEY(metric_id) REFERENCES metrics(id)
        )
        """,
    )

    # metric groups
    _exec(
        cur,
        """
        CREATE TABLE metric_groups (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """,
    )
    _exec(
        cur,
        """
        CREATE TABLE group_membership (
            group_id  INTEGER NOT NULL,
            metric_id INTEGER NOT NULL,
            FOREIGN KEY(group_id)  REFERENCES metric_groups(id),
            FOREIGN KEY(metric_id) REFERENCES metrics(id),
            PRIMARY KEY(group_id, metric_id)
        )
        """,
    )

    conn.commit()


def _insert_metric(cur: sqlite3.Cursor, canonical: str, aliases: List[str]) -> int:
    _exec(cur, "INSERT INTO metrics (canonical_name) VALUES (?)", (canonical,))
    metric_id = cur.lastrowid
    for a in aliases:
        _exec(cur, "INSERT INTO metric_aliases (alias, metric_id) VALUES (?, ?)", (a, metric_id))
    return metric_id


def _get_or_create_group(cur: sqlite3.Cursor, name: str) -> int:
    """Return the *id* of the group called *name*, inserting if necessary."""
    row = cur.execute("SELECT id FROM metric_groups WHERE name = ?", (name,)).fetchone()
    if row:
        return row[0]
    _exec(cur, "INSERT INTO metric_groups (name) VALUES (?)", (name,))
    return cur.lastrowid


def _populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # Primary metric required for the question
    # ---------------------------------------------------------------------
    cg_metric_id = _insert_metric(
        cur,
        canonical="capital_gain_distributions_received",
        aliases=[
            "capital_gain_distributions_received",
            "capital gains dist. recv.",
            "cg_distributions",
        ],
    )

    # yearly absolute amounts (in millions)
    amounts = {2007: 22.1, 2008: 5.6}
    for yr, amt in amounts.items():
        _exec(
            cur,
            "INSERT INTO metric_values (metric_id, year, amount) VALUES (?, ?, ?)",
            (cg_metric_id, yr, amt),
        )

    # dollar change & half-percent change between 2007 and 2008
    dollar_change = amounts[2008] - amounts[2007]  # -16.5
    half_pct = 16.5  # as it appears in the report – only *half* the absolute %
    _exec(
        cur,
        """
        INSERT INTO metric_changes (
            metric_id, year_from, year_to, dollar_change, half_percent_change
        ) VALUES (?, ?, ?, ?, ?)
        """,
        (cg_metric_id, 2007, 2008, dollar_change, half_pct),
    )

    # assign to a group for extra distraction
    non_op_group_id = _get_or_create_group(cur, "non_operating")
    _exec(cur, "INSERT INTO group_membership (group_id, metric_id) VALUES (?, ?)", (non_op_group_id, cg_metric_id))

    # ---------------------------------------------------------------------
    # Insert several **distractor** metrics with randomised data.
    # ---------------------------------------------------------------------
    distractor_metrics = [
        "other_than_temporary_impairments_recognized",
        "net_gains_losses_realized_on_fund_dispositions",
        "net_gain_loss_recognized_on_fund_holdings",
        "compensation_and_related_costs",
        "advertising_and_promotion_spending",
    ]

    random.seed(42)
    for name in distractor_metrics:
        m_id = _insert_metric(cur, canonical=name, aliases=[name, name.upper()])
        # fabricate yearly amounts around random numbers
        amt_2007 = round(random.uniform(1.0, 100.0), 1)
        # perturb 2008 value randomly
        amt_2008 = round(amt_2007 + random.uniform(-50, 50), 1)
        for yr, amt in [(2007, amt_2007), (2008, amt_2008)]:
            _exec(
                cur,
                "INSERT INTO metric_values (metric_id, year, amount) VALUES (?, ?, ?)",
                (m_id, yr, amt),
            )

        # ensure a unique group name by basing it on the full canonical name
        group_name = f"group_{name}"
        grp_id = _get_or_create_group(cur, group_name)
        _exec(cur, "INSERT INTO group_membership (group_id, metric_id) VALUES (?, ?)", (grp_id, m_id))

        # store change row (with a derived half-percent for extra noise)
        d_change = amt_2008 - amt_2007
        half_pct_rand = round(abs(d_change) / (amt_2007 if amt_2007 else 1) * 50, 1)
        _exec(
            cur,
            "INSERT INTO metric_changes VALUES (?, ?, ?, ?, ?)",
            (m_id, 2007, 2008, d_change, half_pct_rand),
        )

    conn.commit()


def generate_db(db_path: Path):
    """Create the augmented SQLite database at *db_path*."""
    conn = sqlite3.connect(db_path)
    try:
        _create_schema(conn)
        _populate_data(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Create an augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    db_file = Path(args.output)
    if db_file.exists():
        db_file.unlink()  # ensure a clean slate

    generate_db(db_file)
    print(f"[synthetic_db_generator_augmented] Database created at {db_file.resolve()}")


if __name__ == "__main__":
    main()