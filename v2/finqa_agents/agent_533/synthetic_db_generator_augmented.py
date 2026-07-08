import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# Synthetic DB (augmented) – adds more tables / rows to increase complexity
# ---------------------------------------------------------------------------


def create_schema(conn: sqlite3.Connection):
    """Create a richer schema than the minimal one from the basic version.

    Tables
    ------
    allowance_types
        Lookup table that enumerates different allowance categories (borrowed,
        other, etc.)
    fiscal_years
        Stores distinct fiscal‐year values.  Normalised so that other tables
        reference the *id* rather than the raw integer.
    projects
        Separate construction projects – allowances are now booked at the
        project level so that an agent must aggregate across projects.
    construction_allowances
        Fact table that records an allowance *amount* per
        (project, fiscal_year, allowance_type).
    """

    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS allowance_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS fiscal_years (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS projects (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS construction_allowances (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id        INTEGER NOT NULL,
            fiscal_year_id    INTEGER NOT NULL,
            allowance_type_id INTEGER NOT NULL,
            amount            INTEGER NOT NULL,
            -- FK constraints (not enforced in SQLite by default but useful for
            -- documentation purposes)
            FOREIGN KEY (project_id)        REFERENCES projects(id),
            FOREIGN KEY (fiscal_year_id)    REFERENCES fiscal_years(id),
            FOREIGN KEY (allowance_type_id) REFERENCES allowance_types(id)
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Seed data – embeds the numeric values that appear in the original scenario
# but distributes them across *multiple projects* and mixes in distracting
# extra years / allowance types.
# ---------------------------------------------------------------------------


def seed_lookup_tables(conn: sqlite3.Connection):
    cur = conn.cursor()

    allowance_types = ["borrowed", "other", "capitalised-interest"]
    fiscal_years = [2015, 2016, 2017, 2018, 2019]
    projects = [
        "Transmission Upgrade",  # P1
        "Water Treatment Plant",  # P2
        "Solar Farm"  # extra irrelevant project
    ]

    cur.executemany(
        "INSERT OR IGNORE INTO allowance_types (name) VALUES (?);",
        [(n,) for n in allowance_types],
    )
    cur.executemany(
        "INSERT OR IGNORE INTO fiscal_years (year) VALUES (?);",
        [(y,) for y in fiscal_years],
    )
    cur.executemany(
        "INSERT OR IGNORE INTO projects (name) VALUES (?);",
        [(p,) for p in projects],
    )

    conn.commit()


def _id_by_name(conn: sqlite3.Connection, table: str, name_column: str, value):
    cur = conn.execute(
        f"SELECT id FROM {table} WHERE {name_column} = ? LIMIT 1;", (value,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Value {value!r} not found in {table}.{name_column}")
    return row[0]


def seed_fact_table(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helpers to fetch FK ids quickly
    borrowed_id = _id_by_name(conn, "allowance_types", "name", "borrowed")
    other_id = _id_by_name(conn, "allowance_types", "name", "other")
    interest_id = _id_by_name(conn, "allowance_types", "name", "capitalised-interest")

    fy_id = lambda yr: _id_by_name(conn, "fiscal_years", "year", yr)
    pj_id = lambda nm: _id_by_name(conn, "projects", "name", nm)

    # ------------------------------------------------------------------
    # Canonical numbers for *borrowed* allowance that the OEM task asks
    # for.  They are split across two projects so that the agent has to
    # aggregate.
    # ------------------------------------------------------------------
    borrowed_rows = [
        # year, project, amount
        (2018, "Transmission Upgrade", 7),
        (2018, "Water Treatment Plant", 6),  # total 13
        (2017, "Transmission Upgrade", 5),
        (2017, "Water Treatment Plant", 3),  # total 8
        (2016, "Transmission Upgrade", 2),
        (2016, "Water Treatment Plant", 4),  # total 6
        # Additional noise years (should be ignored by correct plan)
        (2019, "Transmission Upgrade", 6),
        (2019, "Water Treatment Plant", 4),  # total 10 – distractor
    ]

    # "Other funds" allowance mirroring original scenario but also split
    other_rows = [
        (2018, "Transmission Upgrade", 12),
        (2018, "Water Treatment Plant", 12),
        (2017, "Transmission Upgrade", 10),
        (2017, "Water Treatment Plant", 9),
        (2016, "Transmission Upgrade", 8),
        (2016, "Water Treatment Plant", 7),
        # Noise year
        (2015, "Transmission Upgrade", 5),
    ]

    # Completely irrelevant allowance type to further distract
    interest_rows = [
        (2018, "Solar Farm", 20),
        (2019, "Solar Farm", 18),
    ]

    # Transform into rows ready for INSERT
    def build_rows(raw_rows, allowance_type_id):
        return [
            (pj_id(project), fy_id(year), allowance_type_id, amount)
            for (year, project, amount) in raw_rows
        ]

    payload = (
        build_rows(borrowed_rows, borrowed_id)
        + build_rows(other_rows, other_id)
        + build_rows(interest_rows, interest_id)
    )

    cur.executemany(
        """
        INSERT INTO construction_allowances (
            project_id, fiscal_year_id, allowance_type_id, amount
        ) VALUES (?, ?, ?, ?);
        """,
        payload,
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be created/overwritten",
    )
    args = parser.parse_args()

    db_path = Path(args.output).expanduser()
    if db_path.exists():
        db_path.unlink()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        seed_lookup_tables(conn)
        seed_fact_table(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
