import argparse
import sqlite3
from pathlib import Path
from datetime import datetime


def create_database(db_path: Path):
    """Create a richer SQLite schema that models segments, reporting units and
    their goodwill–impairment history.  Additional (irrelevant) data rows are
    inserted to increase the search space for an agent.  All business‐critical
    data needed to answer the target question are, of course, present as well.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Schema definition
    # ------------------------------------------------------------------

    # Top-level operating segments (adds another potential hop)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            segment_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL UNIQUE,
            headquarters    TEXT,
            created_at      TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """
    )

    # Reporting units (each belongs to exactly one segment)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reporting_units (
            unit_id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL UNIQUE,
            segment_id      INTEGER NOT NULL,
            acquisition_date TEXT,            -- YYYY-MM-DD
            FOREIGN KEY (segment_id) REFERENCES segments (segment_id)
        );
        """
    )

    # Goodwill impairment events (each tied to a reporting unit)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS impairment_events (
            event_id                       INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_id                        INTEGER NOT NULL,
            event_date                     TEXT NOT NULL,   -- YYYY-MM-DD
            impairment_charge_millions     INTEGER NOT NULL,
            remaining_goodwill_millions    INTEGER NOT NULL,
            notes                          TEXT,
            FOREIGN KEY (unit_id) REFERENCES reporting_units (unit_id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Helper – idempotent insertion that returns the row id
    # ------------------------------------------------------------------
    def _get_or_create(table: str, key_col: str, key_val: str, additional_cols=None):
        if additional_cols is None:
            additional_cols = {}
        cur.execute(
            f"SELECT rowid FROM {table} WHERE {key_col} = ?;",
            (key_val,),
        )
        row = cur.fetchone()
        if row:
            return int(row[0])
        # Assemble columns/values for INSERT
        all_cols = [key_col] + list(additional_cols.keys())
        placeholders = ", ".join(["?"] * len(all_cols))
        sql = f"INSERT INTO {table} ({', '.join(all_cols)}) VALUES ({placeholders});"
        cur.execute(sql, (key_val, *additional_cols.values()))
        return int(cur.lastrowid)

    # ------------------------------------------------------------------
    # Populate tables – first the segments, then reporting units, then events
    # ------------------------------------------------------------------

    # 1) Segments
    segments = [
        ("Resource Industries", "Irving, TX"),
        ("Construction Industries", "Peoria, IL"),
        ("Energy & Transportation", "Houston, TX"),
    ]
    segment_ids = {}
    for name, hq in segments:
        segment_ids[name] = _get_or_create(
            "segments",
            "name",
            name,
            {"headquarters": hq},
        )

    # 2) Reporting units (including some irrelevant ones to add noise)
    reporting_units = [
        ("Surface Mining & Technology", "Resource Industries", "2011-07-08"),
        ("Global Construction", "Construction Industries", "2010-01-15"),
        ("Drilling Solutions", "Energy & Transportation", "2012-11-20"),
        ("Marine Power Systems", "Energy & Transportation", "2009-03-31"),
    ]
    unit_ids = {}
    for name, segment_name, acq_date in reporting_units:
        unit_ids[name] = _get_or_create(
            "reporting_units",
            "name",
            name,
            {
                "segment_id": segment_ids[segment_name],
                "acquisition_date": acq_date,
            },
        )

    # 3) Impairment events (target + distractors)
    impairment_events = [
        # TARGET EVENT ‑ this is the only row critical for the answer
        (
            unit_ids["Surface Mining & Technology"],
            "2016-10-01",
            595,
            629,
            "Goodwill impairment due to commodity downturn",
        ),
        # Distractor events
        (
            unit_ids["Surface Mining & Technology"],
            "2014-07-01",
            0,
            1240,
            "Annual assessment – no impairment recognised",
        ),
        (
            unit_ids["Global Construction"],
            "2015-12-15",
            250,
            900,
            "Restructuring impact in Latin America",
        ),
        (
            unit_ids["Drilling Solutions"],
            "2018-09-30",
            110,
            415,
            "Market contraction impairment",
        ),
    ]

    cur.executemany(
        """
        INSERT INTO impairment_events (
            unit_id,
            event_date,
            impairment_charge_millions,
            remaining_goodwill_millions,
            notes
        ) VALUES (?, ?, ?, ?, ?);
        """,
        impairment_events,
    )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.parent != Path(""):
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # Overwrite existing DB to ensure determinism across runs
    if db_path.exists():
        db_path.unlink()

    create_database(db_path)


if __name__ == "__main__":
    main()
