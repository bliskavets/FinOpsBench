import argparse
import os
import sqlite3
from typing import Dict, List, Tuple

# -----------------------------
# Helper / connection utilities
# -----------------------------

def create_connection(db_path: str) -> sqlite3.Connection:
    """Create (and replace if exists) the SQLite DB located at *db_path*."""
    if os.path.exists(db_path):
        os.remove(db_path)
    conn = sqlite3.connect(db_path)
    # Make sure foreign-key constraints are enforced.
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# -----------------------------
# Schema definition
# -----------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE manufacturers (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE airlines (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL,
            country TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE aircraft_models (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT UNIQUE NOT NULL,
            manufacturer_id INTEGER NOT NULL,
            FOREIGN KEY (manufacturer_id) REFERENCES manufacturers (id)
        );
        """
    )

    cur.execute(
        """
        -- Store technical specs one-row-per-spec to allow easy decoys
        CREATE TABLE aircraft_specs (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            model_id INTEGER NOT NULL,
            spec_key TEXT NOT NULL,
            spec_val TEXT NOT NULL,
            FOREIGN KEY (model_id) REFERENCES aircraft_models (id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fleets (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            airline_id INTEGER NOT NULL,
            model_id   INTEGER NOT NULL,
            owned      INTEGER,
            leased     INTEGER,
            total      INTEGER,
            FOREIGN KEY (airline_id) REFERENCES airlines(id),
            FOREIGN KEY (model_id)   REFERENCES aircraft_models(id)
        );
        """
    )

    conn.commit()


# -----------------------------
# Data population helpers
# -----------------------------

def _insert_manufacturers(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert a handful of manufacturers and return a mapping name -> id."""
    manufacturers = ["Airbus", "Boeing", "Embraer", "McDonnell Douglas", "Bombardier"]
    cur = conn.cursor()
    for name in manufacturers:
        cur.execute("INSERT INTO manufacturers (name) VALUES (?)", (name,))
    conn.commit()
    return {name: idx for idx, name in cur.execute("SELECT id, name FROM manufacturers")}


def _insert_airlines(conn: sqlite3.Connection) -> Dict[str, int]:
    """Insert several airlines (American Airlines + decoys) and return mapping name -> id."""
    airlines = [
        ("American Airlines", "United States"),
        ("Delta Air Lines", "United States"),
        ("United Airlines", "United States"),
        ("Lufthansa", "Germany"),
    ]
    cur = conn.cursor()
    for name, country in airlines:
        cur.execute("INSERT INTO airlines (name, country) VALUES (?, ?)", (name, country))
    conn.commit()
    return {name: idx for idx, name in cur.execute("SELECT id, name FROM airlines")}


def _insert_models_and_specs(conn: sqlite3.Connection, mfg_id: Dict[str, int]) -> Dict[str, int]:
    """Insert aircraft models plus their average seating capacity spec.
    Returns mapping model_name -> model_id.
    """
    # (model name, manufacturer, avg seating capacity)
    models: List[Tuple[str, str, int]] = [
        # Airbus models present in scenario
        ("Airbus A319", "Airbus", 128),
        ("Airbus A320", "Airbus", 150),
        ("Airbus A321", "Airbus", 178),
        ("Airbus A330-200", "Airbus", 258),
        ("Airbus A330-300", "Airbus", 291),
        # Extra Airbus models (decoys)
        ("Airbus A220-300", "Airbus", 145),
        ("Airbus A350-900", "Airbus", 300),
        # Boeing models
        ("Boeing 737-800", "Boeing", 160),
        ("Boeing 757-200", "Boeing", 179),
        ("Boeing 767-300ER", "Boeing", 211),
        ("Boeing 777-200ER", "Boeing", 263),
        ("Boeing 777-300ER", "Boeing", 310),
        ("Boeing 787-8", "Boeing", 226),
        ("Boeing 787-9", "Boeing", 285),
        # Regional jets & other manufacturers
        ("Embraer 190", "Embraer", 99),
        ("CRJ900", "Bombardier", 76),
        ("MD-80", "McDonnell Douglas", 140),
    ]

    cur = conn.cursor()
    for model_name, mfg_name, _ in models:
        cur.execute(
            "INSERT INTO aircraft_models (name, manufacturer_id) VALUES (?, ?)",
            (model_name, mfg_id[mfg_name]),
        )
    conn.commit()

    # Insert specs (just average seating capacity spec_key = "avg_seating_capacity")
    name_to_id: Dict[str, int] = {name: mid for mid, name in cur.execute("SELECT id, name FROM aircraft_models")}

    for model_name, _mfg_name, capacity in models:
        cur.execute(
            "INSERT INTO aircraft_specs (model_id, spec_key, spec_val) VALUES (?, 'avg_seating_capacity', ?)",
            (name_to_id[model_name], str(capacity)),
        )
    conn.commit()

    return name_to_id


def _insert_fleets(conn: sqlite3.Connection, airline_id: Dict[str, int], model_id: Dict[str, int]):
    """Populate the fleets table for each airline with owned/leased counts.
    Values for counts are not important for the target query so we keep them simple.
    """
    fleet_rows: List[Tuple[int, int, int, int, int]] = []  # airline_id, model_id, owned, leased, total

    # American Airlines fleet — reflects the scenario counts (somewhat simplified)
    aa_models = [
        ("Airbus A319", 19, 106, 125),
        ("Airbus A320", 10, 41, 51),
        ("Airbus A321", 153, 46, 199),
        ("Airbus A330-200", 15, 0, 15),
        ("Airbus A330-300", 4, 5, 9),
        ("Boeing 737-800", 123, 161, 284),
        ("Boeing 757-200", 39, 12, 51),
        ("Boeing 767-300ER", 28, 3, 31),
        ("Boeing 777-200ER", 44, 3, 47),
        ("Boeing 777-300ER", 18, 2, 20),
        ("Boeing 787-8", 17, 0, 17),
        ("Boeing 787-9", 4, 0, 4),
        ("Embraer 190", 20, 0, 20),
        ("MD-80", 25, 32, 57),
    ]
    for model_name, owned, leased, total in aa_models:
        fleet_rows.append((airline_id["American Airlines"], model_id[model_name], owned, leased, total))

    # Delta Air Lines – a mixture including some Airbus models (decoys for agent)
    delta_models = [
        ("Airbus A220-300", 30, 25, 55),
        ("Airbus A319", 57, 0, 57),
        ("Airbus A321", 100, 20, 120),
        ("Boeing 737-800", 77, 13, 90),
        ("Boeing 767-300ER", 35, 0, 35),
        ("CRJ900", 0, 70, 70),
    ]
    for model_name, owned, leased, total in delta_models:
        fleet_rows.append((airline_id["Delta Air Lines"], model_id[model_name], owned, leased, total))

    # United Airlines – purely decoy data
    ua_models = [
        ("Boeing 777-200ER", 50, 5, 55),
        ("Boeing 787-9", 20, 0, 20),
        ("Airbus A350-900", 0, 45, 45),
    ]
    for model_name, owned, leased, total in ua_models:
        fleet_rows.append((airline_id["United Airlines"], model_id[model_name], owned, leased, total))

    cur = conn.cursor()
    cur.executemany(
        "INSERT INTO fleets (airline_id, model_id, owned, leased, total) VALUES (?, ?, ?, ?, ?)",
        fleet_rows,
    )
    conn.commit()


# -----------------------------
# Main entry point
# -----------------------------

def populate_data(conn: sqlite3.Connection):
    mfg_map = _insert_manufacturers(conn)
    airline_map = _insert_airlines(conn)
    model_map = _insert_models_and_specs(conn, mfg_map)
    _insert_fleets(conn, airline_map, model_map)


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic SQLite database for the airline fleet scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    conn = create_connection(args.output)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
