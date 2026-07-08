import argparse
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates an *augmented* SQLite database that mirrors a more realistic equity
compensation record-keeping system.  The original (minimal) database held the
bare two numbers required to compute the answer.  The augmented version breaks
those numbers into multiple tables, adds legitimate-looking but ultimately
irrelevant records and generally lengthens the reasoning path an agent must
follow.

The schema now looks like this:

1. executives
   id            INTEGER  primary key
   name          TEXT
   is_spouse     INTEGER  (0 / 1) – spouse records are marked so
   is_executive  INTEGER  (0 / 1) – only TRUE for actual executives / directors

2. group_summary
   id                  INTEGER  primary key
   group_name          TEXT
   record_date         TEXT      ISO date string
   executive_count     INTEGER
   current_share_count INTEGER   (the table value that *excludes* unvested RSUs)

3. rsu_awards
   id            INTEGER  primary key
   person_id     INTEGER  foreign key -> executives(id)
   award_type    TEXT     (e.g. "new-hire", "annual", etc.)
   quantity      INTEGER  number of RSUs in the grant
   vesting_date  TEXT     ISO date string when the RSUs fully vest
   vested        INTEGER  (0 / 1) – whether the RSUs have vested as of
                              the *table date* (60-day look-ahead window)

   Only the rows where vested = 0 represent the “unvested restricted stock
   units that were excluded from the table” – i.e. the ones that must be
   *added back* when answering the question.

Additional noise / decoys
-------------------------
• Extra executives without any unvested RSUs (so they should NOT contribute to
  the sum).
• Non-executive employees with large unvested RSUs (should also be ignored).
• Vested RSU grants for the relevant executives (already included in the table
  share count; they therefore must be ignored as well).

All irrelevant rows are crafted such that, if an agent naively sums every RSU
row, it will arrive at the wrong answer.  The correct answer remains reachable
by (1) fetching the current share count for the group from `group_summary` and
(2) summing ONLY rsu_awards where `vested = 0` for the individuals that belong
in the group (executives plus the single spouse whose holdings are aggregated
with the executive).
"""

# ----------------------------------------------------------------------------
# Data to reproduce the correct answer (taken from the scenario)
# ----------------------------------------------------------------------------
BASE_GROUP_SHARES = 8_352_396  # reported in the ownership table

UNVESTED_RSU_RAW = {
    "Timothy D. Cook": 600_000,
    "Tony Fadell": 210_000,
    "Tony Fadell – spouse": 40_000,
    "Ronald B. Johnson": 450_000,
    "Peter Oppenheimer": 450_000,
}

# ----------------------------------------------------------------------------
# Helper routines
# ----------------------------------------------------------------------------

def _iso_date(days_from_today: int) -> str:
    return (datetime.utcnow() + timedelta(days=days_from_today)).date().isoformat()


def create_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1. Create tables
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS executives (
            id            INTEGER PRIMARY KEY,
            name          TEXT,
            is_spouse     INTEGER DEFAULT 0,
            is_executive  INTEGER DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS group_summary (
            id                  INTEGER PRIMARY KEY,
            group_name          TEXT,
            record_date         TEXT,
            executive_count     INTEGER,
            current_share_count INTEGER
        );

        CREATE TABLE IF NOT EXISTS rsu_awards (
            id           INTEGER PRIMARY KEY,
            person_id    INTEGER,
            award_type   TEXT,
            quantity     INTEGER,
            vesting_date TEXT,
            vested       INTEGER,
            FOREIGN KEY (person_id) REFERENCES executives(id)
        );
        """
    )

    # ---------------------------------------------------------------------
    # 2. Populate the executives table (subset + decoys)
    # ---------------------------------------------------------------------
    exec_rows = [
        ("Timothy D. Cook", 0, 1),
        ("Tony Fadell", 0, 1),
        ("Tony Fadell – spouse", 1, 0),  # spouse, not an exec
        ("Ronald B. Johnson", 0, 1),
        ("Peter Oppenheimer", 0, 1),
        ("William V. Campbell", 0, 1),  # exec *without* unvested RSUs
        ("Random Non-Exec Employee", 0, 0),
    ]
    cur.executemany(
        "INSERT INTO executives (name, is_spouse, is_executive) VALUES (?, ?, ?);",
        exec_rows,
    )

    # Map names -> IDs for FK insertion later
    cur.execute("SELECT id, name FROM executives;")
    name_to_id = {row[1]: row[0] for row in cur.fetchall()}

    # ---------------------------------------------------------------------
    # 3. Insert the single group summary record (the figure shown in the 10-K)
    # ---------------------------------------------------------------------
    cur.execute(
        """
        INSERT INTO group_summary (group_name, record_date, executive_count, current_share_count)
        VALUES (?, ?, ?, ?);
        """,
        (
            "All current executive officers and directors as a group (14 persons)",
            _iso_date(0),
            14,
            BASE_GROUP_SHARES,
        ),
    )

    # ---------------------------------------------------------------------
    # 4. Insert RSU grants – both the critical *unvested* ones and a slew of
    #    irrelevant decoys to raise the noise floor.
    # ---------------------------------------------------------------------
    rsu_rows = []

    # (A) The UNVESTED grants we need to add later (vested = 0)
    for person, qty in UNVESTED_RSU_RAW.items():
        rsu_rows.append(
            (
                name_to_id[person],
                "annual",
                qty,
                _iso_date(365),  # vest in one year
                0,  # NOT vested yet – these were excluded from the table
            )
        )

    # (B) VESTED grants for the same people – should be ignored when
    #     computing the answer (vested = 1)
    for person in UNVESTED_RSU_RAW.keys():
        rsu_rows.append(
            (
                name_to_id[person],
                "old-grant",
                50_000,
                _iso_date(-400),  # already vested long ago
                1,
            )
        )

    # (C) Large unvested grants for a *non-executive* (decoy)
    rsu_rows.append(
        (
            name_to_id["Random Non-Exec Employee"],
            "hiring bonus",
            999_999,
            _iso_date(700),
            0,
        )
    )

    # (D) Additional irrelevant vested grants for an exec without any unvested
    rsu_rows.append(
        (
            name_to_id["William V. Campbell"],
            "old-grant",
            120_000,
            _iso_date(-200),
            1,
        )
    )

    cur.executemany(
        """
        INSERT INTO rsu_awards (person_id, award_type, quantity, vesting_date, vested)
        VALUES (?, ?, ?, ?, ?);
        """,
        rsu_rows,
    )

    # Commit everything and close
    conn.commit()
    conn.close()


# -------------------------------------------------------------------------
# Main entry point
# -------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be created",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # always start fresh for reproducibility
    create_db(db_path)


if __name__ == "__main__":
    main()
