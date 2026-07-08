import argparse
import os
import random
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# This *augmented* database is intentionally more elaborate than the initial
# one.  We model multiple property types across several fiscal years so that
# an agent has to pick the correct year (2017, per the scenario text) and the
# correct property type before it can compute the requested percentage.
# ---------------------------------------------------------------------------

DB_DEFAULT_PATH = "synthetic_finance.db"

# Core property types referenced in the disclosure
CORE_TYPES = [
    "triple-net",
    "seniors housing operating",
    "outpatient medical",
]

# Additional noise‐inducing property types that are *not* required to answer
# the question.  Their presence is meant to increase the search space for the
# agent.
EXTRA_TYPES = [
    "long-term acute care",
    "skilled nursing",
    "behavioral health",
]

ALL_TYPES = CORE_TYPES + EXTRA_TYPES

# Years we will generate data for.  Only 2017 contains the canonical values
# from the source document.
YEARS = [2015, 2016, 2017, 2018, 2019]

# Canonical 2017 numbers taken from the scenario table.
CANONICAL_2017 = {
    "triple-net": 573,
    "seniors housing operating": 443,
    "outpatient medical": 270,
}
TOTAL_2017 = sum(CANONICAL_2017.values())  # 1286, matches the disclosure.


# ---------------------------------------------------------------------------
# Data-generation helpers
# ---------------------------------------------------------------------------

def random_props_for_noise(min_val: int = 50, max_val: int = 800) -> int:
    """Return a semi-realistic, but ultimately arbitrary, property count."""
    return random.randint(min_val, max_val)


def build_rows() -> list:
    """Construct the full list of rows for insertion into `property_stats`."""
    rows = []

    for year in YEARS:
        for p_type in ALL_TYPES:
            if year == 2017 and p_type in CANONICAL_2017:
                num_props = CANONICAL_2017[p_type]
            else:
                # Random noise for every other combination.
                num_props = random_props_for_noise()

            # NOI values are completely irrelevant for the current question;
            # still, we generate plausible numbers to avoid obvious shortcuts.
            noi = num_props * random.randint(1500, 4000)  # dollars in thousands

            rows.append(
                {
                    "year": year,
                    "property_type": p_type,
                    "noi": noi,
                    "number_of_properties": num_props,
                }
            )

    # We *do not* insert an explicit "totals" row anymore – the agent will
    # have to derive it by summing the per-type values for 2017.
    return rows


# ---------------------------------------------------------------------------
# SQLite schema creation
# ---------------------------------------------------------------------------

def create_schema(cursor: sqlite3.Cursor):
    cursor.executescript(
        """
        -- Normalised schema split across two tables to increase indirection.
        CREATE TABLE property_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE property_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_type_id INTEGER NOT NULL,
            fiscal_year INTEGER NOT NULL,
            noi INTEGER NOT NULL,
            number_of_properties INTEGER NOT NULL,
            FOREIGN KEY (property_type_id) REFERENCES property_types(id)
        );
        """
    )


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Insert all property types first and keep a mapping to their generated IDs.
    cur.executemany(
        "INSERT INTO property_types (name) VALUES (?)",
        [(t,) for t in ALL_TYPES],
    )
    conn.commit()

    cur.execute("SELECT id, name FROM property_types")
    id_map = {name: pid for pid, name in cur.fetchall()}

    rows_to_insert = build_rows()
    cur.executemany(
        """
        INSERT INTO property_stats (
            property_type_id, fiscal_year, noi, number_of_properties
        ) VALUES (
            :property_type_id, :year, :noi, :number_of_properties
        )
        """,
        [
            {
                "property_type_id": id_map[row["property_type"]],
                "year": row["year"],
                "noi": row["noi"],
                "number_of_properties": row["number_of_properties"],
            }
            for row in rows_to_insert
        ],
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Entrypoint helpers
# ---------------------------------------------------------------------------

def create_db(db_path: str):
    # Ensure the parent directory exists.
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    # Remove any pre-existing file so that reruns start from a clean slate.
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn.cursor())
        populate_data(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# CLI wrapper
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance DB for the Welltower scenario."
    )
    parser.add_argument(
        "--output",
        default=DB_DEFAULT_PATH,
        help="Path where the SQLite file will be written.",
    )
    args = parser.parse_args()

    # Seed is fixed for reproducibility of the random noise.
    random.seed(42)

    create_db(args.output)


if __name__ == "__main__":
    main()
