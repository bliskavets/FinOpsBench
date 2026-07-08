import argparse
import sqlite3
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Synthetic **augmented** finance DB generator
# ---------------------------------------------------------------------------
# Compared with the minimal database, this augmented version normalises the
# schema, introduces multiple fiscal years, several lookup tables and a few
# "distractor" records that are *not* needed to answer the 2013 Aeronautics
# percentage question.  Only the 2013 records of the six relevant business
# segments reproduce the figures from the original table (total 74.9 million
# sq-ft across all segments).
# ---------------------------------------------------------------------------

def create_schema(cur: sqlite3.Cursor):
    """Create all tables in normalised form."""

    # Lookup tables
    cur.execute("DROP TABLE IF EXISTS segment")
    cur.execute("DROP TABLE IF EXISTS facility_type")
    cur.execute("DROP TABLE IF EXISTS segment_floor_space")

    cur.execute(
        """
        CREATE TABLE segment (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE facility_type (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE segment_floor_space (
            segment_id      INTEGER NOT NULL,
            facility_type_id INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            square_feet_mil REAL    NOT NULL,
            FOREIGN KEY(segment_id)      REFERENCES segment(id),
            FOREIGN KEY(facility_type_id) REFERENCES facility_type(id),
            PRIMARY KEY (segment_id, facility_type_id, fiscal_year)
        );
        """
    )


def seed_lookup_tables(cur: sqlite3.Cursor) -> Tuple[Dict[str, int], Dict[str, int]]:
    """Populate `segment` and `facility_type` lookup tables and return
    dictionaries mapping names to the generated integer IDs."""

    segments = [
        # Six relevant business segments
        "aeronautics",
        "information systems & global solutions",
        "missiles and fire control",
        "mission systems and training",
        "space systems",
        "corporate activities",
        # A distractor segment that will *not* have 2013 data
        "emerging technologies",
    ]

    facilities = ["owned", "leased", "gov_owned"]

    cur.executemany("INSERT INTO segment(name) VALUES (?)", [(s,) for s in segments])
    cur.executemany("INSERT INTO facility_type(name) VALUES (?)", [(f,) for f in facilities])

    # Build the name -> id mapping
    cur.execute("SELECT id, name FROM segment")
    segment_ids = {name: _id for _id, name in cur.fetchall()}

    cur.execute("SELECT id, name FROM facility_type")
    facility_ids = {name: _id for _id, name in cur.fetchall()}

    return segment_ids, facility_ids


def insert_floor_space(
    cur: sqlite3.Cursor,
    segment_ids: Dict[str, int],
    facility_ids: Dict[str, int],
):
    """Insert floor-space figures for fiscal years 2012 and 2013.

    2013 values exactly replicate the original table, ensuring the correct
    answer remains 30 %.  2012 contains arbitrary distracting values.
    """

    # Helper for convenience
    def add_records(
        records: List[Tuple[str, str, int, float]]
    ) -> None:
        cur.executemany(
            """
            INSERT INTO segment_floor_space
                (segment_id, facility_type_id, fiscal_year, square_feet_mil)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    segment_ids[seg],
                    facility_ids[f_type],
                    year,
                    sqft,
                )
                for seg, f_type, year, sqft in records
            ],
        )

    # --------------------------------------------------
    # 2013 (figures from the disclosure — values in millions sq-ft)
    # --------------------------------------------------
    _2013_data = {
        "aeronautics": (5.8, 2.7, 14.2),
        "information systems & global solutions": (2.5, 5.7, 0.0),
        "missiles and fire control": (4.2, 5.1, 1.3),
        "mission systems and training": (5.8, 5.3, 0.4),
        "space systems": (8.5, 1.6, 7.9),
        "corporate activities": (3.0, 0.9, 0.0),
    }

    records_2013: List[Tuple[str, str, int, float]] = []
    for seg_name, (owned, leased, gov) in _2013_data.items():
        records_2013.extend(
            [
                (seg_name, "owned", 2013, owned),
                (seg_name, "leased", 2013, leased),
                (seg_name, "gov_owned", 2013, gov),
            ]
        )

    # --------------------------------------------------
    # 2012 (noise / distractor data)
    # --------------------------------------------------
    _2012_data = {
        "aeronautics": (6.1, 2.5, 14.0),
        "information systems & global solutions": (2.6, 5.5, 0.1),
        "missiles and fire control": (4.0, 5.0, 1.1),
        "mission systems and training": (5.6, 5.2, 0.3),
        "space systems": (8.2, 1.8, 8.0),
        "corporate activities": (3.1, 1.0, 0.0),
        "emerging technologies": (1.5, 0.5, 0.2),  # Only appears in 2012
    }

    records_2012: List[Tuple[str, str, int, float]] = []
    for seg_name, (owned, leased, gov) in _2012_data.items():
        records_2012.extend(
            [
                (seg_name, "owned", 2012, owned),
                (seg_name, "leased", 2012, leased),
                (seg_name, "gov_owned", 2012, gov),
            ]
        )

    # Bulk-insert everything
    add_records(records_2013 + records_2012)


def create_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    segment_ids, facility_ids = seed_lookup_tables(cur)
    insert_floor_space(cur, segment_ids, facility_ids)

    conn.commit()
    conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with multi-table, multi-year structure.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the sqlite database will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
