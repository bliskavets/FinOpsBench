import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def _exec(cur: sqlite3.Cursor, sql: str, params: Tuple = ()):  # tiny wrapper
    cur.execute(sql, params)


def seed_base_tables(cur: sqlite3.Cursor):
    """Create and populate *plans* and *plan_aliases* tables with both useful
    and distracting data.
    """
    # ------------------------------------------------------------------
    # Main tables definitions
    # ------------------------------------------------------------------
    _exec(
        cur,
        """
        CREATE TABLE IF NOT EXISTS plans (
            plan_id     INTEGER PRIMARY KEY,
            plan_name   TEXT NOT NULL UNIQUE
        );
        """,
    )

    _exec(
        cur,
        """
        CREATE TABLE IF NOT EXISTS plan_aliases (
            alias_id INTEGER PRIMARY KEY,
            plan_id  INTEGER NOT NULL,
            alias    TEXT    NOT NULL,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """,
    )

    # ------------------------------------------------------------------
    # Insert data
    # ------------------------------------------------------------------
    plans: List[Tuple[int, str]] = [
        (1, "BFI Post-Retirement Healthcare Plan"),
        # noise / decoys
        (2, "Republic Services Employee Savings Plan"),
        (3, "Allied Waste Management Pension Plan"),
        (4, "International Longshoremen Retirement Fund"),
        (5, "Municipal Sanitation Executive Deferred Comp Plan"),
    ]
    cur.executemany("INSERT OR IGNORE INTO plans (plan_id, plan_name) VALUES (?, ?);", plans)

    aliases: List[Tuple[int, int, str]] = [
        # aliases for the real plan (plan 1)
        (1, 1, "bfi healthcare"),
        (2, 1, "post retirement healthcare"),
        # aliases for noise plans
        (3, 2, "rs employee 401k"),
        (4, 3, "awm pension"),
        (5, 4, "ilr fund"),
        (6, 5, "ms exec dcp"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO plan_aliases (alias_id, plan_id, alias) VALUES (?, ?, ?);",
        aliases,
    )


def seed_liabilities(cur: sqlite3.Cursor):
    """Create a two-layer structure for liabilities and populate it with both
    relevant and irrelevant numbers.  The *relevant* total should remain 2.5.
    """
    # ------------------------------------------------------------------
    # Table definitions
    # ------------------------------------------------------------------
    _exec(
        cur,
        """
        CREATE TABLE IF NOT EXISTS liability_groups (
            group_id    INTEGER PRIMARY KEY,
            plan_id     INTEGER NOT NULL,
            group_desc  TEXT,
            FOREIGN KEY (plan_id) REFERENCES plans(plan_id)
        );
        """,
    )

    _exec(
        cur,
        """
        CREATE TABLE IF NOT EXISTS liability_entries (
            entry_id       INTEGER PRIMARY KEY,
            group_id       INTEGER NOT NULL,
            reference_tag  TEXT    NOT NULL,
            amount_mil     REAL    NOT NULL,
            FOREIGN KEY (group_id) REFERENCES liability_groups(group_id)
        );
        """,
    )

    # ------------------------------------------------------------------
    # Insert groups for each plan
    # ------------------------------------------------------------------
    liability_groups: List[Tuple[int, int, str]] = [
        (1, 1, "acquisition_and_fy2008"),  # relevant group
        (2, 1, "projected_future_liabilities"),  # distraction for plan 1
        # noise plans groups
        (3, 2, "fy2008"),
        (4, 3, "legacy"),
        (5, 4, "estimated"),
        (6, 5, "assumed"),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO liability_groups (group_id, plan_id, group_desc) VALUES (?, ?, ?);",
        liability_groups,
    )

    # ------------------------------------------------------------------
    # Insert liability entries
    # ------------------------------------------------------------------
    entries: List[Tuple[int, int, str, float]] = [
        # ------------------------------------------------------------------
        # The ONLY two figures that matter for the target question (plan_id=1)
        # ------------------------------------------------------------------
        (1, 1, "acquisition_date", 1.2),
        (2, 1, "2008-12-31",        1.3),
        # ------------------------------------------------------------------
        # *Distracting* future liabilities for the same plan
        # (if an agent naively sums everything, it will get a wrong answer)
        # ------------------------------------------------------------------
        (3, 2, "2012-12-31", 1.0),
        (4, 2, "2013-12-31", 1.1),
        # ------------------------------------------------------------------
        # Numbers for other plans (completely irrelevant)
        # ------------------------------------------------------------------
        (5, 3, "2008-12-31", 5.0),
        (6, 4, "2008-12-31", 9.2),
        (7, 5, "2008-12-31", 4.4),
    ]
    cur.executemany(
        """
        INSERT OR REPLACE INTO liability_entries (entry_id, group_id, reference_tag, amount_mil)
        VALUES (?, ?, ?, ?);
        """,
        entries,
    )


def create_augmented_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    seed_base_tables(cur)
    seed_liabilities(cur)

    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# CLI entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent and not db_path.parent.exists():
        db_path.parent.mkdir(parents=True)

    create_augmented_db(db_path)


if __name__ == "__main__":
    main()
