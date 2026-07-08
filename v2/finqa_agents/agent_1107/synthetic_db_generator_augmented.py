import argparse
import random
import sqlite3
from pathlib import Path
from typing import Dict, List

################################################################################
# synthetic_db_generator_augmented.py                                          #
# --------------------------------------------------------------------------- #
# A more sophisticated version of the initial database generator.             #
#                                                                              #
# Design goals for the augmented DB:                                           #
#   1.  Separate normalised dimension tables (entities, dates) so that the     #
#       agent can no longer simply query a single wide table.                  #
#   2.  Introduce extra, irrelevant entities / dates to increase search space. #
#   3.  Add an additional table (index_metadata) that can mis-lead an agent.   #
#   4.  Preserve, *exactly*, the key rows needed to solve the original task.   #
################################################################################


# --------------------------------------------------------------------------- #
# Canonical data necessary for the task                                        #
# --------------------------------------------------------------------------- #
TASK_CRITICAL_DATA: Dict[str, Dict[str, float]] = {
    "cadence design systems inc.": {
        "12/28/02": 100.00,
        "1/3/04": 149.92,
        "1/1/05": 113.38,
        "12/31/05": 138.92,
        "12/30/06": 147.04,
        "12/29/07": 139.82,
    },
    "s & p 500": {
        "12/28/02": 100.00,
        "1/3/04": 128.68,
        "1/1/05": 142.69,
        "12/31/05": 149.70,
        "12/30/06": 173.34,
        "12/29/07": 182.87,
    },
}

# Additional distractor entities
ADDITIONAL_ENTITIES: List[str] = [
    "nasdaq composite",
    "s & p information technology",
    "dow jones industrial average",
    "random tech corp",
    "some small cap index",
    "imaginary biotech plc",
]

# Generate synthetic noisy return series for distractors (makes DB larger)
random.seed(42)
DISTRACTOR_DATA: Dict[str, Dict[str, float]] = {}
all_dates: List[str] = [
    "12/28/02",
    "6/30/03",
    "1/3/04",
    "7/2/04",
    "1/1/05",
    "6/30/05",
    "12/31/05",
    "6/30/06",
    "12/30/06",
    "6/30/07",
    "12/29/07",
    "6/28/08",
]
for entity in ADDITIONAL_ENTITIES:
    base = 100.0 + random.uniform(-5, 5)
    growth = random.uniform(0.85, 1.25)
    DISTRACTOR_DATA[entity] = {}
    val = base
    for date in all_dates:
        val *= growth * random.uniform(0.97, 1.05)
        DISTRACTOR_DATA[entity][date] = round(val, 2)

# Merge everything together for insertion convenience
COMBINED_DATA: Dict[str, Dict[str, float]] = {
    **TASK_CRITICAL_DATA,
    **DISTRACTOR_DATA,
}

# --------------------------------------------------------------------------- #
# Database creation                                                             #
# --------------------------------------------------------------------------- #

def create_database(db_path: Path) -> None:
    """Create a normalised SQLite schema with extra distractor structures."""

    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # Ensure idempotency
        cur.execute("DROP TABLE IF EXISTS cumulative_returns;")
        cur.execute("DROP TABLE IF EXISTS entities;")
        cur.execute("DROP TABLE IF EXISTS dates;")
        cur.execute("DROP TABLE IF EXISTS index_metadata;")

        # Dimension tables
        cur.execute(
            """
            CREATE TABLE entities (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE dates (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL UNIQUE -- kept as TEXT for simplicity
            );
            """
        )

        # Fact table
        cur.execute(
            """
            CREATE TABLE cumulative_returns (
                entity_id INTEGER NOT NULL,
                date_id   INTEGER NOT NULL,
                value     REAL    NOT NULL,
                PRIMARY KEY (entity_id, date_id),
                FOREIGN KEY (entity_id) REFERENCES entities(id),
                FOREIGN KEY (date_id)   REFERENCES dates(id)
            );
            """
        )

        # Extra, irrelevant metadata (distractor table)
        cur.execute(
            """
            CREATE TABLE index_metadata (
                entity_id INTEGER PRIMARY KEY,
                inception_year INTEGER,
                region TEXT,
                sector_focus TEXT,
                FOREIGN KEY (entity_id) REFERENCES entities(id)
            );
            """
        )

        # Insert dimensions
        for entity in COMBINED_DATA.keys():
            cur.execute("INSERT INTO entities(name) VALUES (?);", (entity,))

        for date in all_dates:
            cur.execute("INSERT OR IGNORE INTO dates(date) VALUES (?);", (date,))

        # Insert fact rows
        # Map dim values to IDs first for speed
        cur.execute("SELECT id, name FROM entities;")
        entity_to_id = {name: eid for eid, name in cur.fetchall()}
        cur.execute("SELECT id, date FROM dates;")
        date_to_id = {d: did for did, d in cur.fetchall()}

        rows_to_insert = []
        for entity, date_values in COMBINED_DATA.items():
            for date, value in date_values.items():
                # Some distractor dates might not have been in all_dates list
                # Ensure the date exists in dim table.
                if date not in date_to_id:
                    cur.execute("INSERT OR IGNORE INTO dates(date) VALUES (?);", (date,))
                    date_to_id[date] = cur.lastrowid if cur.lastrowid else date_to_id[date]
                rows_to_insert.append(
                    (
                        entity_to_id[entity],
                        date_to_id[date],
                        value,
                    )
                )

        cur.executemany(
            "INSERT INTO cumulative_returns(entity_id, date_id, value) VALUES (?,?,?);",
            rows_to_insert,
        )

        # Populate metadata with random noise
        for entity, eid in entity_to_id.items():
            cur.execute(
                "INSERT INTO index_metadata(entity_id, inception_year, region, sector_focus) VALUES (?,?,?,?);",
                (
                    eid,
                    random.choice(range(1950, 2020)),
                    random.choice(["North America", "Europe", "Asia", "Global"]),
                    random.choice(["Technology", "Healthcare", "Finance", "Multi-sector"]),
                ),
            )

        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created.",
    )
    args = parser.parse_args()

    create_database(Path(args.output))


if __name__ == "__main__":
    main()
