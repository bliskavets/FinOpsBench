import argparse
import sqlite3
from pathlib import Path
from typing import List, Tuple

"""
Augmented synthetic database generator for the 3M share-repurchase scenario.

The *basic* generator created a single table with two rows.  To increase the
reasoning depth required from an agent we now model the corporate artefacts
more faithfully:

    board_meetings
    ├─ id               INTEGER  primary-key
    ├─ meeting_date     TEXT     ISO date (YYYY-MM-DD)
    └─ purpose          TEXT

    repurchase_programs
    ├─ id                     INTEGER  primary-key
    ├─ board_meeting_id       INTEGER  fk→board_meetings(id)
    ├─ authorization_cap_bil  REAL     authorised amount *in billions USD*
    ├─ currency               TEXT     (kept for completeness – always "USD")
    └─ status                 TEXT     one of {active, replaced, closed}

    program_links             -- captures replacement relationships
    ├─ id               INTEGER primary-key
    ├─ old_program_id   INTEGER fk→repurchase_programs(id)
    ├─ new_program_id   INTEGER fk→repurchase_programs(id)
    └─ link_date        TEXT    ISO date the replacement became effective

Only *one* link is relevant to the question – the 2014 programme being
replaced by the 2016 programme – but several *distractor* records are added so
that an agent must filter the dataset intelligently.
"""

###############################################################################
# Helpers                                                                     #
###############################################################################

def create_tables(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS board_meetings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            meeting_date TEXT NOT NULL,
            purpose TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS repurchase_programs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            board_meeting_id INTEGER NOT NULL,
            authorization_cap_bil REAL NOT NULL,
            currency TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY(board_meeting_id) REFERENCES board_meetings(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS program_links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            old_program_id INTEGER NOT NULL,
            new_program_id INTEGER NOT NULL,
            link_date TEXT NOT NULL,
            FOREIGN KEY(old_program_id) REFERENCES repurchase_programs(id),
            FOREIGN KEY(new_program_id) REFERENCES repurchase_programs(id)
        )
        """
    )
    conn.commit()


def populate_sample_data(conn: sqlite3.Connection) -> None:
    """Insert a richer set of meetings & programmes.

    NB: we wipe any existing data so that the generator is *idempotent*.
    """
    cur = conn.cursor()

    # Purge existing content first
    for tbl in ("program_links", "repurchase_programs", "board_meetings"):
        cur.execute(f"DELETE FROM {tbl}")

    # ------------------------------------------------------------------
    # 1.  Board meetings
    # ------------------------------------------------------------------
    meetings: List[Tuple[str, str]] = [
        ("2012-08-15", "Quarterly board meeting – authorisations"),
        ("2014-02-01", "Authorise larger share-repurchase programme"),
        ("2016-02-01", "Replace 2014 programme with new cap"),
        ("2018-05-10", "Routine capital allocation review"),
    ]
    cur.executemany(
        "INSERT INTO board_meetings (meeting_date, purpose) VALUES (?, ?)", meetings
    )

    # Fetch the *generated* primary-keys so that we can reference them
    cur.execute("SELECT id, meeting_date FROM board_meetings")
    meeting_id_map = {row[1]: row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # 2.  Repurchase programmes (some are distractors)
    # ------------------------------------------------------------------
    programmes: List[Tuple[int, float, str, str]] = [
        # meeting_id, cap, currency, status
        (meeting_id_map["2012-08-15"], 7.0, "USD", "closed"),
        (meeting_id_map["2014-02-01"], 12.0, "USD", "replaced"),   # <-- old
        (meeting_id_map["2016-02-01"], 10.0, "USD", "active"),     # <-- new
        (meeting_id_map["2018-05-10"], 9.0, "USD", "active"),      # distractor
    ]
    cur.executemany(
        """
        INSERT INTO repurchase_programs
              (board_meeting_id, authorization_cap_bil, currency, status)
        VALUES (?, ?, ?, ?)
        """,
        programmes,
    )

    # Obtain programme ids for link creation
    cur.execute(
        "SELECT id, board_meeting_id FROM repurchase_programs"
    )
    prog_rows = cur.fetchall()
    prog_by_meeting = {row[1]: row[0] for row in prog_rows}

    # ------------------------------------------------------------------
    # 3.  Replacement links
    # ------------------------------------------------------------------
    links: List[Tuple[int, int, str]] = [
        (
            prog_by_meeting[meeting_id_map["2014-02-01"]],
            prog_by_meeting[meeting_id_map["2016-02-01"]],
            "2016-02-01",
        ),
        # Example of an irrelevant (future) replacement to mislead naive agents
        (
            prog_by_meeting[meeting_id_map["2016-02-01"]],
            prog_by_meeting[meeting_id_map["2018-05-10"]],
            "2018-05-10",
        ),
    ]
    cur.executemany(
        """
        INSERT INTO program_links (old_program_id, new_program_id, link_date)
        VALUES (?, ?, ?)
        """,
        links,
    )

    conn.commit()

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database for the share-repurchase scenario."
    )
    parser.add_argument(
        "--db_path",
        required=False,
        help="Path where the SQLite DB will be created (preferred flag)",
    )
    parser.add_argument(
        "--output",
        required=False,
        help="Alias for --db_path (kept for backwards compatibility)",
    )
    args = parser.parse_args()

    target_path = args.db_path or args.output or "synthetic_finance.db"
    Path(target_path).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(target_path)
    try:
        create_tables(conn)
        populate_sample_data(conn)
        print(f"Augmented synthetic DB written to {target_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()