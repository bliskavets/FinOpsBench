import argparse
import sqlite3
from pathlib import Path
from random import uniform, seed

###############################################################################
# synthetic_db_generator_augmented.py                                         #
# --------------------------------------------------------------------------- #
# This is the *augmented* version of the DB generator.  Compared with the      #
# minimal version it                                                        
#   • introduces a proper relational schema (segments <1–N> floor_space)
#   • stores each (owned / leased / gov-owned) figure as a *separate row*      #
#     instead of keeping a ready-made `total` column; an agent therefore has   #
#     to *aggregate* before it can compute percentages.                        #
#   • adds extra years (2012, 2014) PLUS completely irrelevant segments in     #
#     order to lengthen the reasoning path and increase the chance of traps.   #
###############################################################################

DB_DEFAULT_PATH = Path("synthetic_finance.db")

# --------------------------------------------------------------------------- #
# SCHEMA                                                                      #
#   segments(                                                                 #
#       id        INTEGER  PRIMARY KEY AUTOINCREMENT,                         #
#       name      TEXT     UNIQUE NOT NULL,                                   #
#       active    INTEGER  NOT NULL DEFAULT 1                                 #
#   )                                                                          #
#                                                                              #
#   floor_space(                                                               #
#       id          INTEGER  PRIMARY KEY AUTOINCREMENT,                        #
#       segment_id  INTEGER  NOT NULL,                                         #
#       year        INTEGER  NOT NULL,                                         #
#       component   TEXT     NOT NULL CHECK(component IN                       #
#                               ('owned','leased','gov_owned')),               #
#       square_ft   REAL     NOT NULL,                                         #
#       FOREIGN KEY(segment_id) REFERENCES segments(id)                        #
#   )                                                                          #
# --------------------------------------------------------------------------- #

SEGMENTS_MAIN = [
    "Aeronautics",
    "Information Systems & Global Solutions",
    "Missiles and Fire Control",
    "Mission Systems and Training",
    "Space Systems",
    "Corporate Activities",
]

# Some *noise* segments that are absolutely irrelevant for the asked question.
SEGMENTS_NOISE = [
    "Cyber Solutions",
    "Global Logistics",
    "Advanced R&D",
]

# Figures for 2013 copied from the original disclosure (in *millions* of sq ft)
DATA_2013 = {
    "Aeronautics":                           dict(owned=5.8, leased=2.7, gov_owned=14.2),
    "Information Systems & Global Solutions":dict(owned=2.5, leased=5.7, gov_owned=0.0),
    "Missiles and Fire Control":             dict(owned=4.2, leased=5.1, gov_owned=1.3),
    "Mission Systems and Training":          dict(owned=5.8, leased=5.3, gov_owned=0.4),
    "Space Systems":                         dict(owned=8.5, leased=1.6, gov_owned=7.9),
    "Corporate Activities":                  dict(owned=3.0, leased=0.9, gov_owned=0.0),
}

# For 2012 & 2014 we generate pseudo-random numbers to enlarge the dataset;
# these numbers **must not** interfere with 2013 calculations, therefore they
# are placed only for segments already in `SEGMENTS_MAIN` and the additional
# noise segments.
seed(42)  # deterministic so that the script is idempotent


def random_component_value():
    """Return a random float in the plausible range [0.5 .. 15.0]."""
    return round(uniform(0.5, 15.0), 1)


def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT    UNIQUE NOT NULL,
            active  INTEGER NOT NULL DEFAULT 1
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS floor_space (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id  INTEGER NOT NULL,
            year        INTEGER NOT NULL,
            component   TEXT    NOT NULL CHECK(component IN ('owned','leased','gov_owned')),
            square_ft   REAL    NOT NULL,
            FOREIGN KEY (segment_id) REFERENCES segments(id)
        )
        """
    )
    conn.commit()


def insert_segment(cur: sqlite3.Cursor, name: str) -> int:
    cur.execute("INSERT OR IGNORE INTO segments(name) VALUES (?)", (name,))
    cur.execute("SELECT id FROM segments WHERE name = ?", (name,))
    return cur.fetchone()[0]


def populate_main_year(cur: sqlite3.Cursor, year: int, dataset: dict):
    """Insert the hard-coded dataset for the specified *year*."""
    for seg_name, comps in dataset.items():
        seg_id = insert_segment(cur, seg_name)
        for comp_name, value in comps.items():
            cur.execute(
                """
                INSERT INTO floor_space (segment_id, year, component, square_ft)
                VALUES (?, ?, ?, ?)
                """,
                (seg_id, year, comp_name, value),
            )


def populate_random_year(cur: sqlite3.Cursor, year: int, segments: list[str]):
    """Populate *noise* data for a given year and list of segments."""
    for seg_name in segments:
        seg_id = insert_segment(cur, seg_name)
        for comp_name in ("owned", "leased", "gov_owned"):
            cur.execute(
                "INSERT INTO floor_space (segment_id, year, component, square_ft) VALUES (?, ?, ?, ?)",
                (seg_id, year, comp_name, random_component_value()),
            )


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # 1) Deterministic, relevant data for 2013
    populate_main_year(cur, 2013, DATA_2013)

    # 2) Random *noise* data for 2012 & 2014 covering main + extra segments
    populate_random_year(cur, 2012, SEGMENTS_MAIN + SEGMENTS_NOISE)
    populate_random_year(cur, 2014, SEGMENTS_MAIN + SEGMENTS_NOISE)

    conn.commit()


def main(db_path: Path):
    # Ensure deterministic rebuild
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate *augmented* synthetic finance DB.")
    parser.add_argument(
        "--output",
        type=Path,
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite DB should be written.",
    )
    args = parser.parse_args()
    main(args.output)
