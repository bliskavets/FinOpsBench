import argparse
import sqlite3
import random
from pathlib import Path

"""
synthetic_db_generator_augmented.py
----------------------------------
Builds an *augmented* SQLite database that contains a richer schema than the
minimal version.  The goal is to make the retrieval path towards the correct
answer a little longer (and therefore harder for an agent) while still keeping
all the information required to answer the question intact.

Schema
======
periods
    id            INTEGER PRIMARY KEY AUTOINCREMENT
    label         TEXT UNIQUE              -- "2012", "2013", …, "thereafter", …
    start_year    INTEGER                  -- first year covered by the label
    end_year      INTEGER                  -- last year (NULL if open-ended)
    is_aggregate  INTEGER                  -- 0/1 flag (e.g. "total")

debt_types
    id            INTEGER PRIMARY KEY AUTOINCREMENT
    name          TEXT UNIQUE              -- e.g. "joint venture debt"

debt_amounts
    debt_type_id  INTEGER                  -- FK → debt_types.id
    period_id     INTEGER                  -- FK → periods.id
    amount        INTEGER                  -- amount in *dollars*

The primary key of (debt_type_id, period_id) guarantees at most one entry per
combination.

Aside from the data that are truly required (joint-venture debt for the seven
period labels that appear in the original markdown table), we also insert a
bunch of *irrelevant* rows for other debt categories and additional period
labels.  Those serve as distractors so that a naïve agent might pick the wrong
values.
"""

# ---------------------------------------------------------------------------
# Hard-coded source data that MUST stay true to the original scenario
# ---------------------------------------------------------------------------
JOINT_VENTURE_DEBT_TRUE_VALUES = {
    "2012": 176_457,
    "2013": 93_683,
    "2014": 123_983,
    "2015": 102_476,
    "2016": 527_814,
    "thereafter": 800_102,
    "total": 1_824_515,
}

# Debt categories that are *not* relevant to the answer, populated with dummy
# numbers so as to increase the search space.
DISTRACTOR_DEBT_CATEGORIES = [
    "property mortgages",
    "revolving credit facility",
    "trust preferred securities",
    "senior unsecured notes",
    "capital lease",
    "ground leases",
    "estimated interest expense",
]

PERIOD_LABELS_CORE = [
    "2012",
    "2013",
    "2014",
    "2015",
    "2016",
    "thereafter",
    "total",
]

# Some *extra* period labels that are irrelevant to the current question but
# that will make the DB larger and a bit more confusing.
EXTRA_PERIOD_LABELS = ["2011", "2017", "2018", "2019", "2020"]

# Helper to fabricate distracting dollar amounts in a plausible range.
RNG = random.Random(42)  # deterministic for reproducibility

def _fake_amount(low: int = 10_000, high: int = 3_000_000) -> int:
    return RNG.randint(low, high)


# ---------------------------------------------------------------------------
# Database construction logic
# ---------------------------------------------------------------------------

def build_database(db_path: str) -> None:
    # Ensure parent directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create tables -------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS periods (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            label        TEXT    UNIQUE NOT NULL,
            start_year   INTEGER,
            end_year     INTEGER,
            is_aggregate INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS debt_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE IF NOT EXISTS debt_amounts (
            debt_type_id INTEGER NOT NULL,
            period_id    INTEGER NOT NULL,
            amount       INTEGER NOT NULL,
            PRIMARY KEY (debt_type_id, period_id),
            FOREIGN KEY (debt_type_id) REFERENCES debt_types(id) ON DELETE CASCADE,
            FOREIGN KEY (period_id)    REFERENCES periods(id)    ON DELETE CASCADE
        );
        """
    )

    # 2. Insert period rows --------------------------------------------------
    def insert_period(label: str, start_year: int | None, end_year: int | None, is_aggregate: bool = False):
        cur.execute(
            """
            INSERT OR IGNORE INTO periods (label, start_year, end_year, is_aggregate)
            VALUES (?, ?, ?, ?);
            """,
            (label, start_year, end_year, int(is_aggregate)),
        )

    # Core periods (truthful data)
    for lbl in PERIOD_LABELS_CORE:
        if lbl.isdigit():
            yr = int(lbl)
            insert_period(lbl, yr, yr, False)
        elif lbl == "thereafter":
            insert_period("thereafter", 2017, None, False)
        elif lbl == "total":
            insert_period("total", None, None, True)

    # Extra distractor periods
    for lbl in EXTRA_PERIOD_LABELS:
        yr = int(lbl)
        insert_period(lbl, yr, yr, False)

    # 3. Insert debt types ---------------------------------------------------
    all_debt_categories = DISTRACTOR_DEBT_CATEGORIES + ["joint venture debt"]
    for name in all_debt_categories:
        cur.execute(
            "INSERT OR IGNORE INTO debt_types (name) VALUES (?);",
            (name,),
        )

    # Build helper caches for FK look-ups
    cur.execute("SELECT id, label FROM periods;")
    period_id_by_label = {label: pid for pid, label in cur.fetchall()}

    cur.execute("SELECT id, name FROM debt_types;")
    debt_type_id_by_name = {name: dtid for dtid, name in cur.fetchall()}

    # 4. Insert *true* joint-venture debt numbers ---------------------------
    jvd_type_id = debt_type_id_by_name["joint venture debt"]
    for label, amount in JOINT_VENTURE_DEBT_TRUE_VALUES.items():
        period_id = period_id_by_label[label]
        cur.execute(
            """
            INSERT OR REPLACE INTO debt_amounts (debt_type_id, period_id, amount)
            VALUES (?, ?, ?);
            """,
            (jvd_type_id, period_id, amount),
        )

    # 5. Insert *fake* data for the distractor debt categories --------------
    for name in DISTRACTOR_DEBT_CATEGORIES:
        dtid = debt_type_id_by_name[name]
        # populate both core and extra periods with random amounts
        for label in PERIOD_LABELS_CORE + EXTRA_PERIOD_LABELS:
            period_id = period_id_by_label[label]
            fake_value = _fake_amount()
            cur.execute(
                """
                INSERT OR REPLACE INTO debt_amounts (debt_type_id, period_id, amount)
                VALUES (?, ?, ?);
                """,
                (dtid, period_id, fake_value),
            )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
