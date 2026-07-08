import argparse
import os
import sqlite3
import random
from datetime import datetime

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _reset_db(db_path: str):
    """Delete an existing DB so we start from a clean slate."""
    if os.path.exists(db_path):
        os.remove(db_path)


def _make_conn(db_path: str):
    """Open a connection with foreign-keys enforcement on."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _generate_facility_name(prefix: str, idx: int) -> str:
    """Deterministically build a (somewhat) realistic facility name."""
    return f"{prefix.upper()}_PLANT_{idx:03d}"

# ---------------------------------------------------------------------------
# Synthetic data blueprint  (all figures taken from the disclosure)
# ---------------------------------------------------------------------------

REGION_COUNTS = {
    "EU": 13,
    "EEMA": 9,
    "ASIA": 13,
    "LATIN_AMERICA_CANADA": 11,
}

FACILITY_TYPES = [
    "FULLY_INTEGRATED",
    "MAKE_PACK",
    "OTHER",
    "WAREHOUSE_ONLY",  # added noise type not referenced in the 46 figure
]

# A mapping that specifies "true" manufacturing facilities (the 46 we care
# about).  Any facility assigned the type WAREHOUSE_ONLY will *not* be counted
# towards manufacturing totals and hence acts as a distractor.
VALID_MANUFACTURING_TYPES = {"FULLY_INTEGRATED", "MAKE_PACK", "OTHER"}

random.seed(42)  # reproducibility

# ---------------------------------------------------------------------------
# Core generator
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    _reset_db(db_path)
    conn = _make_conn(db_path)
    cur = conn.cursor()

    # -------------------- schema --------------------
    cur.executescript(
        """
        CREATE TABLE regions (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            code   TEXT UNIQUE NOT NULL,
            name   TEXT NOT NULL,
            continent TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1 -- 1 = active, 0 = inactive
        );

        CREATE TABLE subregions (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            region_id INTEGER NOT NULL REFERENCES regions(id),
            code      TEXT NOT NULL,
            name      TEXT NOT NULL
        );

        CREATE TABLE facility_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL
        );

        CREATE TABLE facilities (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL,
            region_id    INTEGER NOT NULL REFERENCES regions(id),
            subregion_id INTEGER NOT NULL REFERENCES subregions(id),
            type_id      INTEGER NOT NULL REFERENCES facility_types(id),
            year_built   INTEGER NOT NULL,
            is_active    INTEGER NOT NULL DEFAULT 1
        );

        -- Yearly production stats (noise, not required to answer the Q)
        CREATE TABLE facility_operations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_id INTEGER NOT NULL REFERENCES facilities(id),
            op_year     INTEGER NOT NULL,
            production_units INTEGER NOT NULL  -- in millions of units
        );
        """
    )

    # -------------------- populate regions & subregions --------------------
    region_id_map = {}
    for code in REGION_COUNTS.keys():
        cur.execute(
            "INSERT INTO regions(code, name, continent) VALUES (?, ?, ?);",
            (code, f"{code.title()} Region", _infer_continent(code)),
        )
        rid = cur.lastrowid
        region_id_map[code] = rid

        # Add 3 deterministic sub-regions per region to make joins longer
        for sub_idx in range(1, 4):
            sub_code = f"{code}_S{sub_idx}"
            cur.execute(
                "INSERT INTO subregions(region_id, code, name) VALUES (?, ?, ?);",
                (rid, sub_code, f"Sub-region {sub_idx} of {code}"),
            )

    # -------------------- facility types --------------------
    type_id_map = {}
    for f_type in FACILITY_TYPES:
        cur.execute("INSERT INTO facility_types(code) VALUES (?);", (f_type,))
        type_id_map[f_type] = cur.lastrowid

    # -------------------- facilities --------------------
    for region_code, total_required in REGION_COUNTS.items():
        rid = region_id_map[region_code]
        # Fetch subregions for this region
        cur.execute("SELECT id FROM subregions WHERE region_id = ? ORDER BY id;", (rid,))
        sub_ids = [r[0] for r in cur.fetchall()]

        manuf_created = 0  # true manufacturing facilities counter
        facility_seq = 1
        while manuf_created < total_required:
            name = _generate_facility_name(region_code, facility_seq)
            facility_seq += 1

            # Randomly decide if this particular facility is real manufacturing or just warehouse
            if random.random() < 0.8 or (total_required - manuf_created) == 1:
                f_type = random.choice(list(VALID_MANUFACTURING_TYPES))
                manuf_created += 1
            else:
                f_type = "WAREHOUSE_ONLY"  # distractor entry

            sub_id = random.choice(sub_ids)
            year_built = random.randint(1970, 2019)

            cur.execute(
                """
                INSERT INTO facilities(name, region_id, subregion_id, type_id, year_built)
                VALUES (?, ?, ?, ?, ?);
                """,
                (
                    name,
                    rid,
                    sub_id,
                    type_id_map[f_type],
                    year_built,
                ),
            )

            # add 5 years of fake production stats (noise)
            _insert_op_stats(cur, cur.lastrowid)

        # Add some extra warehouses to further increase noise
        for _ in range(random.randint(1, 4)):
            name = _generate_facility_name(region_code, facility_seq)
            facility_seq += 1
            sub_id = random.choice(sub_ids)
            year_built = random.randint(1970, 2019)
            cur.execute(
                "INSERT INTO facilities(name, region_id, subregion_id, type_id, year_built) VALUES (?, ?, ?, ?, ?);",
                (
                    name,
                    rid,
                    sub_id,
                    type_id_map["WAREHOUSE_ONLY"],
                    year_built,
                ),
            )
            _insert_op_stats(cur, cur.lastrowid, is_manufacturing=False)

    conn.commit()
    conn.close()

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _infer_continent(region_code: str) -> str:
    mapping = {
        "EU": "Europe",
        "EEMA": "Eurasia, Middle-East & Africa",
        "ASIA": "Asia",
        "LATIN_AMERICA_CANADA": "Americas",
    }
    return mapping.get(region_code, "Unknown")


def _insert_op_stats(cursor: sqlite3.Cursor, facility_id: int, is_manufacturing: bool = True):
    current_year = datetime.now().year
    for year in range(current_year - 4, current_year + 1):
        if is_manufacturing:
            prod_units = random.randint(500, 4_000)  # millions
        else:
            prod_units = 0  # warehouses record 0 production
        cursor.execute(
            "INSERT INTO facility_operations(facility_id, op_year, production_units) VALUES (?, ?, ?);",
            (facility_id, year, prod_units),
        )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be created.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
