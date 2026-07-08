import argparse
import os
import sqlite3
from typing import List, Tuple

"""
This *augmented* database generator makes the schema noticeably more
elaborate than the one created in step-2 so that an agent must reason
through additional, potentially distracting, information.  The data
necessary for the correct answer, however, are still present (albeit
embedded in a richer schema) and trace a slightly longer logical path.

Schema outline
--------------
1. states
   id INTEGER PRIMARY KEY
   name TEXT UNIQUE NOT NULL            -- e.g. "mississippi"
   country_code TEXT NOT NULL           -- always "US" in this dataset (allows non-US rows)

2. tax_windows
   id INTEGER PRIMARY KEY
   state_id INTEGER NOT NULL            -- FK -> states.id
   start_year INTEGER NOT NULL
   end_year   INTEGER NOT NULL
   jurisdiction_level TEXT NOT NULL     -- "state" | "federal" | etc.
   is_current BOOLEAN NOT NULL          -- TRUE when the window is still open / under exam
   description TEXT                     -- freeform memo

3. examination_events   [*irrelevant noise*]
   id INTEGER PRIMARY KEY
   tax_window_id INTEGER NOT NULL       -- FK -> tax_windows.id
   event_type TEXT NOT NULL             -- "audit_opened", "audit_closed", etc.
   event_date TEXT NOT NULL             -- ISO date string
   notes TEXT

Only the combination of the *states* and *tax_windows* tables is
needed to answer the question.  The extra *examination_events* table
and non-current windows introduce plausible distractions for LLM
agents.
"""

US_STATES_WINDOWS: List[Tuple[str, List[Tuple[int, int, bool]]]] = [
    # state, list of (start_year, end_year, is_current)
    ("california", [(2003, 2005, False), (2007, 2012, True)]),
    ("louisiana", [(2007, 2012, True)]),
    ("mississippi", [(2004, 2006, False), (2009, 2012, True)]),  # <- target answer window is 2009-2012
    ("virginia", [(2006, 2012, True)]),
    # a few distractors not present in the original disclosure
    ("texas", [(2008, 2011, False), (2012, 2014, True)]),
    ("alabama", [(2009, 2011, True)]),
]

EXTRA_EVENTS = [
    # A handful of noisy event logs (none required for the answer)
    ("mississippi", 2009, "audit_opened", "2009-05-18", "Initial notice received."),
    ("mississippi", 2012, "audit_pending_closure", "2013-02-14", "Awaiting final determination."),
    ("texas", 2012, "audit_opened", "2013-07-09", "Random sample selection.")
]


def create_connection(db_path: str) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    return sqlite3.connect(db_path)


def build_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE states (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            country_code TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE tax_windows (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            state_id INTEGER NOT NULL,
            start_year INTEGER NOT NULL,
            end_year INTEGER NOT NULL,
            jurisdiction_level TEXT NOT NULL,
            is_current INTEGER NOT NULL,  -- 0 / 1 as FALSE / TRUE
            description TEXT,
            FOREIGN KEY(state_id) REFERENCES states(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE examination_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tax_window_id INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            event_date TEXT NOT NULL,
            notes TEXT,
            FOREIGN KEY(tax_window_id) REFERENCES tax_windows(id)
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert states first and keep mapping name -> id
    state_id_map = {}
    for state_name, _ in US_STATES_WINDOWS:
        cur.execute(
            "INSERT INTO states (name, country_code) VALUES (?, ?)",
            (state_name, "US"),
        )
        state_id_map[state_name] = cur.lastrowid

    # Insert tax_windows rows
    for state_name, windows in US_STATES_WINDOWS:
        state_id = state_id_map[state_name]
        for start_year, end_year, is_current in windows:
            cur.execute(
                """
                INSERT INTO tax_windows (
                    state_id, start_year, end_year, jurisdiction_level, is_current, description
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    state_id,
                    start_year,
                    end_year,
                    "state",
                    1 if is_current else 0,
                    "auto-generated synthetic window",
                ),
            )

    conn.commit()

    # Insert extra (noise) events referencing the (possibly) just-created windows
    for state_name, window_start, event_type, event_date, notes in EXTRA_EVENTS:
        # Find the window ID that matches the state and start_year
        cur.execute(
            """
            SELECT tw.id
              FROM tax_windows tw
              JOIN states s ON s.id = tw.state_id
             WHERE s.name = ? AND tw.start_year = ?
            """,
            (state_name, window_start),
        )
        row = cur.fetchone()
        if row is None:
            continue  # safety guard – should not happen
        tw_id = row[0]
        cur.execute(
            """
            INSERT INTO examination_events (tax_window_id, event_type, event_date, notes)
            VALUES (?, ?, ?, ?)
            """,
            (tw_id, event_type, event_date, notes),
        )

    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    # Regenerate from scratch every run
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = create_connection(args.output)
    build_schema(conn)
    populate_data(conn)
    conn.close()


if __name__ == "__main__":
    main()
