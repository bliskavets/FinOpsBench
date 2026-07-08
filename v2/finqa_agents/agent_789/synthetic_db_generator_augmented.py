"""synthetic_db_generator_augmented.py

Augmented synthetic database builder for the CME-style interest-rate
scenario.  The goal of this *augmented* version is to increase the
complexity of the underlying data model so that an agent must traverse
several tables – and potentially sift through irrelevant rows – before
it can obtain the two rates (3.32 % and 3.11 %) required to answer the
question.

Schema (v2 – augmented)
──────────────────────
1. dates
   • id (PK)
   • month  – lowercase string (e.g. "august")
   • year   – integer          (e.g. 2012)

2. instruments
   • id (PK)
   • name – descriptive label (e.g. "fixed-rate notes due 2022")

3. events
   • id (PK)
   • date_id       – FK → dates.id
   • instrument_id – FK → instruments.id
   • description   – free-form text

4. rates
   • id (PK)
   • event_id  – FK → events.id
   • rate_type – TEXT (e.g. "effective", "stated", "decoy")
   • rate_value_pct – REAL (numeric value of the percentage)

Rationale for design decisions
──────────────────────────────
• Splitting information across four tables forces the agent/tooling to
  perform joins or multi-step look-ups.
• Multiple rate entries for the same event (different *rate_type*s) add
  noise: the agent must select the correct *effective* rate.
• Decoy instruments, dates and rates further increase the search space
  without affecting the correctness of the answer if the right filters
  are applied.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _exec_script(conn: sqlite3.Connection, script: str) -> None:  # noqa: D401
    """Run a multi-statement SQL script with foreign-key enforcement."""
    conn.executescript("PRAGMA foreign_keys = ON;" + script)


def _insert_and_get_id(cur: sqlite3.Cursor, statement: str, params: Tuple) -> int:  # noqa: D401
    cur.execute(statement, params)
    return int(cur.lastrowid)


# ---------------------------------------------------------------------------
# Schema creation & seeding
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection) -> None:  # noqa: D401
    _exec_script(
        conn,
        """
        CREATE TABLE IF NOT EXISTS dates (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            month  TEXT    NOT NULL,
            year   INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS instruments (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS events (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            date_id       INTEGER NOT NULL,
            instrument_id INTEGER NOT NULL,
            description   TEXT,
            FOREIGN KEY (date_id)       REFERENCES dates(id),
            FOREIGN KEY (instrument_id) REFERENCES instruments(id)
        );

        CREATE TABLE IF NOT EXISTS rates (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id       INTEGER NOT NULL,
            rate_type      TEXT    NOT NULL,  -- e.g. "effective", "stated", "decoy"
            rate_value_pct REAL    NOT NULL,
            FOREIGN KEY (event_id) REFERENCES events(id)
        );
        """,
    )


def seed_data(conn: sqlite3.Connection) -> None:  # noqa: D401
    cur = conn.cursor()

    # -----------------------------
    # 1️⃣  Insert dates (with dupes)
    # -----------------------------
    date_map = {}
    for month, year in [
        ("august", 2012),
        ("december", 2014),
        ("august", 2012),   # duplicate – will get a different ID, used for decoy 4.73 %
        ("september", 2043),
        ("january", 2018),  # pure noise
    ]:
        date_id = _insert_and_get_id(
            cur,
            "INSERT INTO dates (month, year) VALUES (?, ?);",
            (month, year),
        )
        date_map[(month, year, len(date_map))] = date_id  # key extended with counter to keep duplicates distinct

    # -----------------------------
    # 2️⃣  Insert instruments
    # -----------------------------
    instr_map = {}
    for name in [
        "fixed rate notes due 2022",  # target – 3.32 %
        "fixed rate notes due 2025",  # target – 3.11 %
        "fixed rate notes due 2043",  # decoy – 4.73 %
        "commercial paper programme",  # noise
    ]:
        instr_id = _insert_and_get_id(
            cur,
            "INSERT INTO instruments (name) VALUES (?);",
            (name,),
        )
        instr_map[name] = instr_id

    # -----------------------------
    # 3️⃣  Insert events (linking date & instrument)
    # -----------------------------
    # Helper to fetch the *first* matching date_id – simplifies seeding.
    def date_id(month: str, year: int) -> int:  # noqa: D401
        for key, _id in date_map.items():
            if key[0] == month and key[1] == year:
                return _id
        raise KeyError("Date not found – seeding error.")

    event_rows: List[Tuple[int, int, str]] = [
        # id is autoincremented
        (date_id("august", 2012), instr_map["fixed rate notes due 2022"], "Swap fixed effective rate at 3.32 %"),
        (date_id("december", 2014), instr_map["fixed rate notes due 2025"], "Swap fixed effective rate at 3.11 %"),
        # Decoy using *duplicate* August 2012 date row (ensures ambiguity)
        (list(date_map.values())[2], instr_map["fixed rate notes due 2043"], "Swap fixed effective rate at 4.73 %"),
        # Extra noise events
        (date_id("january", 2018), instr_map["commercial paper programme"], "Shelf registration renewal"),
    ]
    event_id_map: List[int] = []
    for d_id, i_id, desc in event_rows:
        eid = _insert_and_get_id(
            cur,
            "INSERT INTO events (date_id, instrument_id, description) VALUES (?, ?, ?);",
            (d_id, i_id, desc),
        )
        event_id_map.append(eid)

    # -----------------------------
    # 4️⃣  Insert rates (multiple per event to add clutter)
    # -----------------------------
    # Helper for brevity
    def add_rate(event_idx: int, rate_type: str, value: float) -> None:  # noqa: D401
        cur.execute(
            "INSERT INTO rates (event_id, rate_type, rate_value_pct) VALUES (?, ?, ?);",
            (event_id_map[event_idx], rate_type, value),
        )

    # Target events – both have one *effective* and one *stated* rate (decoy)
    add_rate(0, "effective", 3.32)
    add_rate(0, "stated", 3.00)  # decoy stated coupon

    add_rate(1, "effective", 3.11)
    add_rate(1, "stated", 3.00)  # decoy stated coupon

    # Decoy event – only effective (but irrelevant to the question)
    add_rate(2, "effective", 4.73)

    # Noise event – various meaningless rates
    add_rate(3, "stated", 2.15)
    add_rate(3, "decoy", 5.00)

    conn.commit()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination .db file (will be overwritten if exists)",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser().resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        seed_data(conn)

    print(f"[augmented-db] SQLite database created at: {db_path}")


if __name__ == "__main__":
    main()
