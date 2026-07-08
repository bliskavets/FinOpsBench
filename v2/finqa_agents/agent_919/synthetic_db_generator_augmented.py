import argparse
import sqlite3
import os
from datetime import date


############################################
# Synthetic Augmented Database Generator   #
############################################
#
# Schema Overview (augmented for complexity)
# ------------------------------------------
# 1. fiscal_year
#       id              INTEGER  PRIMARY KEY AUTOINCREMENT
#       year_label      INTEGER  -- e.g., 2019 corresponds to fiscal year 2019
#       start_date      TEXT     -- ISO date string (YYYY-MM-DD)
#       end_date        TEXT
#
# 2. classification_stage
#       id              INTEGER  PRIMARY KEY AUTOINCREMENT
#       name            TEXT UNIQUE NOT NULL  -- e.g., 'segment_operating_profit'
#
# 3. position_type
#       id              INTEGER  PRIMARY KEY AUTOINCREMENT
#       name            TEXT UNIQUE NOT NULL  -- e.g., 'net_loss_reclassified'
#
# 4. commodity_position_values
#       id                      INTEGER PRIMARY KEY AUTOINCREMENT
#       fiscal_year_id          INTEGER NOT NULL  REFERENCES fiscal_year(id)
#       position_type_id        INTEGER NOT NULL  REFERENCES position_type(id)
#       classification_stage_id INTEGER NOT NULL  REFERENCES classification_stage(id)
#       value_in_millions       REAL    NOT NULL
#
# The answer to the task can be obtained by selecting rows from
# commodity_position_values where position_type.name = 'net_loss_reclassified'
# AND classification_stage.name = 'segment_operating_profit' for fiscal years
# 2017-2019, and then averaging their value_in_millions.
#
# A variety of extra rows are inserted to make the environment noisier and
# force multi-hop reasoning by an agent.
############################################

def create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE fiscal_year (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year_label INTEGER NOT NULL UNIQUE,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL
        );
    """)

    cur.execute("""
        CREATE TABLE classification_stage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
    """)

    cur.execute("""
        CREATE TABLE position_type (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );
    """)

    cur.execute("""
        CREATE TABLE commodity_position_values (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            position_type_id INTEGER NOT NULL,
            classification_stage_id INTEGER NOT NULL,
            value_in_millions REAL NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(id),
            FOREIGN KEY (position_type_id) REFERENCES position_type(id),
            FOREIGN KEY (classification_stage_id) REFERENCES classification_stage(id)
        );
    """)

    conn.commit()


def seed_reference_tables(conn: sqlite3.Connection):
    """Insert rows into fiscal_year, classification_stage, and position_type."""
    cur = conn.cursor()

    # Fiscal years 2016-2020 for additional noise
    fiscal_years = [
        (2016, date(2015, 5, 31), date(2016, 5, 29)),
        (2017, date(2016, 5, 30), date(2017, 5, 28)),
        (2018, date(2017, 5, 29), date(2018, 5, 27)),
        (2019, date(2018, 5, 28), date(2019, 5, 26)),
        (2020, date(2019, 5, 27), date(2020, 5, 31)),  # assume 53-week FY for fun
    ]
    cur.executemany(
        "INSERT INTO fiscal_year (year_label, start_date, end_date) VALUES (?, ?, ?);",
        [(y, s.isoformat(), e.isoformat()) for y, s, e in fiscal_years],
    )

    # Classification stages
    stages = [
        "unallocated_corporate_items",
        "segment_operating_profit",
        "other_internal_category",  # noise
    ]
    cur.executemany(
        "INSERT INTO classification_stage (name) VALUES (?);",
        [(s,) for s in stages],
    )

    # Position types (include distractors)
    position_types = [
        "net_loss_reclassified",  # the key one we care about
        "net_gain_mark_to_market",
        "grain_inventory_mtm",
        "energy_input_hedge",
    ]
    cur.executemany(
        "INSERT INTO position_type (name) VALUES (?);",
        [(p,) for p in position_types],
    )

    conn.commit()


def _get_id(conn: sqlite3.Connection, table: str, name_column: str, value):
    """Fetch id for a given unique name/value pair from a reference table."""
    cur = conn.cursor()
    cur.execute(f"SELECT id FROM {table} WHERE {name_column} = ?", (value,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Value '{value}' not found in table {table}")
    return row[0]


def seed_commodity_positions(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper to fetch ids quickly
    fy_id = lambda yr: _get_id(conn, "fiscal_year", "year_label", yr)
    stage_id = lambda name: _get_id(conn, "classification_stage", "name", name)
    pos_id = lambda name: _get_id(conn, "position_type", "name", name)

    rows = []

    # Insert the relevant rows for answer (net_loss_reclassified at segment_operating_profit)
    answer_values = {
        2017: 32.0,
        2018: 11.3,
        2019: 10.0,
    }
    for yr, val in answer_values.items():
        rows.append(
            (
                fy_id(yr),
                pos_id("net_loss_reclassified"),
                stage_id("segment_operating_profit"),
                val,
            )
        )

    # Insert some misleading rows: same position but wrong stage
    misleading_stage_values = {
        2017: -5.0,
        2018: 3.3,
        2019: -1.1,
    }
    for yr, val in misleading_stage_values.items():
        rows.append(
            (
                fy_id(yr),
                pos_id("net_loss_reclassified"),
                stage_id("unallocated_corporate_items"),
                val,
            )
        )

    # Insert other position types across years (noise)
    for yr in range(2016, 2021):
        rows.extend(
            [
                (
                    fy_id(yr),
                    pos_id("net_gain_mark_to_market"),
                    stage_id("segment_operating_profit"),
                    5.0 * (yr - 2015) - 12.5,  # arbitrary pattern
                ),
                (
                    fy_id(yr),
                    pos_id("grain_inventory_mtm"),
                    stage_id("segment_operating_profit"),
                    1.3 * (yr - 2016),
                ),
            ]
        )

    # Bulk insert
    cur.executemany(
        """
        INSERT INTO commodity_position_values (
            fiscal_year_id,
            position_type_id,
            classification_stage_id,
            value_in_millions
        ) VALUES (?, ?, ?, ?);
        """,
        rows,
    )

    conn.commit()


def create_augmented_database(db_path: str):
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    try:
        create_tables(conn)
        seed_reference_tables(conn)
        seed_commodity_positions(conn)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB with richer schema.")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path where the SQLite database will be written (default: synthetic_finance.db)")
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
