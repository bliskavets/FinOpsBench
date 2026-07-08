import argparse
import os
import random
import sqlite3
from typing import List, Tuple

"""
Augmented Synthetic Finance Database Generator
==============================================

This script creates a more elaborate SQLite database than the minimal version
so that an LLM agent has to navigate a larger schema and more rows (including
plausible-but-irrelevant noise) to discover the two values that matter for the
question.

Schema (v2 – augmented)
--------------------------------------------------------------
1.  rate_types
        id          INTEGER  PRIMARY KEY AUTOINCREMENT
        code        TEXT     UNIQUE NOT NULL   -- e.g. "effective_income_tax_cont_ops"
        description TEXT                     

2.  rate_components
        id          INTEGER  PRIMARY KEY AUTOINCREMENT
        name        TEXT     UNIQUE NOT NULL  -- e.g. "statutory_us_income_tax_rate"

3.  effective_rates
        year        INTEGER  NOT NULL
        rate_type_id INTEGER NOT NULL          -- FK to rate_types(id)
        value       REAL     NOT NULL          -- e.g. 44.8 for 44.8%
        PRIMARY KEY (year, rate_type_id)

4.  component_rates
        year              INTEGER NOT NULL
        rate_component_id INTEGER NOT NULL     -- FK to rate_components(id)
        value             REAL NOT NULL
        PRIMARY KEY (year, rate_component_id)

Besides the factual rows for 2004–2006 (required for the question), the script
sprinkles extra years (2001-2010 except 2004-2006) with random but internally
consistent values to enlarge the search space.
"""

# ---------------------------------------------------------------------------
# Helper functions & deterministic RNG
# ---------------------------------------------------------------------------

RNG = random.Random(42)  # deterministic output for reproducibility


def _connect(db_path: str) -> sqlite3.Connection:
    """Open a SQLite connection with foreign-keys ON."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _random_component_values() -> Tuple[float, float, float, float]:
    """Return a pseudo-random set of (statutory, foreign, state, other) values."""
    statutory = 35.0  # statutory U.S. rate is largely constant
    foreign_effect = RNG.uniform(-5.0, 12.0)  # could be negative or positive
    state_local = RNG.uniform(1.0, 4.0)
    other = RNG.uniform(-3.0, 3.0)
    # Round to one decimal place like the source document
    return (
        round(statutory, 1),
        round(foreign_effect, 1),
        round(state_local, 1),
        round(other, 1),
    )


# ---------------------------------------------------------------------------
# Schema creation & reference data insertion
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    cur.executescript(
        """
        CREATE TABLE rate_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            description TEXT NOT NULL
        );

        CREATE TABLE rate_components (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE effective_rates (
            year INTEGER NOT NULL,
            rate_type_id INTEGER NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, rate_type_id),
            FOREIGN KEY (rate_type_id) REFERENCES rate_types(id)
        );

        CREATE TABLE component_rates (
            year INTEGER NOT NULL,
            rate_component_id INTEGER NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY (year, rate_component_id),
            FOREIGN KEY (rate_component_id) REFERENCES rate_components(id)
        );
        """
    )


def _insert_reference_data(cur: sqlite3.Cursor) -> None:
    """Insert rows for rate_types and rate_components tables."""
    # 1️⃣  rate_types
    rate_types = [
        ("effective_income_tax_cont_ops", "Effective income tax rate for continuing operations"),
        ("statutory_us_income_tax_rate", "U.S. statutory corporate income tax rate"),
    ]
    cur.executemany(
        "INSERT INTO rate_types (code, description) VALUES (?, ?);",
        rate_types,
    )

    # 2️⃣  rate_components (ordering important for later mapping by index)
    components = [
        "statutory_us_income_tax_rate",
        "effects_of_foreign_operations",
        "state_and_local_income_tax_net_federal",
        "other_tax_effects",
    ]
    cur.executemany(
        "INSERT INTO rate_components (name) VALUES (?);",
        [(c,) for c in components],
    )


def _get_id_by_code(cur: sqlite3.Cursor, table: str, code: str) -> int:
    col = "code" if table == "rate_types" else "name"
    cur.execute(f"SELECT id FROM {table} WHERE {col} = ?;", (code,))
    row = cur.fetchone()
    if row is None:
        raise KeyError(f"No entry found in {table} for {code}")
    return int(row[0])


# ---------------------------------------------------------------------------
# Data population (factual + noise)
# ---------------------------------------------------------------------------

def _populate_factual_rows(cur: sqlite3.Cursor) -> None:
    """Insert the actual 2004–2006 component & effective rates from the document."""

    eff_type_id = _get_id_by_code(cur, "rate_types", "effective_income_tax_cont_ops")
    comp_id_stat = _get_id_by_code(cur, "rate_components", "statutory_us_income_tax_rate")
    comp_id_foreign = _get_id_by_code(cur, "rate_components", "effects_of_foreign_operations")
    comp_id_state = _get_id_by_code(cur, "rate_components", "state_and_local_income_tax_net_federal")
    comp_id_other = _get_id_by_code(cur, "rate_components", "other_tax_effects")

    def _insert_year(year: int, stat: float, foreign: float, state: float, other: float, eff: float):
        comp_rows = [
            (year, comp_id_stat, stat),
            (year, comp_id_foreign, foreign),
            (year, comp_id_state, state),
            (year, comp_id_other, other),
        ]
        cur.executemany(
            "INSERT INTO component_rates (year, rate_component_id, value) VALUES (?,?,?);",
            comp_rows,
        )
        cur.execute(
            "INSERT INTO effective_rates (year, rate_type_id, value) VALUES (?,?,?);",
            (year, eff_type_id, eff),
        )

    # Insert each year explicitly
    _insert_year(2004, 35.0, 0.5, 1.6, -0.9, 36.2)
    _insert_year(2005, 35.0, -0.8, 2.5, -0.4, 36.3)
    _insert_year(2006, 35.0, 9.9, 1.9, -2.0, 44.8)


def _populate_noise_rows(cur: sqlite3.Cursor, years: List[int]) -> None:
    """Insert random internally-consistent component & effective rates."""
    eff_type_id = _get_id_by_code(cur, "rate_types", "effective_income_tax_cont_ops")

    # Fetch component IDs once in deterministic order
    cur.execute("SELECT id FROM rate_components ORDER BY id ASC;")
    comp_ids = [row[0] for row in cur.fetchall()]

    for yr in years:
        statutory, foreign_eff, state_local, other = _random_component_values()
        values = [statutory, foreign_eff, state_local, other]
        # component_rates
        for comp_id, val in zip(comp_ids, values):
            cur.execute(
                "INSERT INTO component_rates (year, rate_component_id, value) VALUES (?,?,?);",
                (yr, comp_id, val),
            )
        # effective_rates (sum of components rounded to one decimal)
        eff_val = round(sum(values), 1)
        cur.execute(
            "INSERT INTO effective_rates (year, rate_type_id, value) VALUES (?,?,?);",
            (yr, eff_type_id, eff_val),
        )


# ---------------------------------------------------------------------------
# Main generation routine
# ---------------------------------------------------------------------------

def generate_augmented_db(db_path: str) -> None:
    """Create the augmented database at *db_path*."""
    if os.path.exists(db_path):
        os.remove(db_path)

    with _connect(db_path) as conn:
        cur = conn.cursor()
        _create_schema(cur)
        _insert_reference_data(cur)
        _populate_factual_rows(cur)

        # Years 2001-2010 inclusive, except the factual years 2004-2006
        noise_years = [y for y in range(2001, 2011) if y not in (2004, 2005, 2006)]
        _populate_noise_rows(cur, noise_years)
        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database with additional distracting data.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    generate_augmented_db(args.output)
    print(
        f"Augmented database created at {args.output} (size: {os.path.getsize(args.output)} bytes)"
    )


if __name__ == "__main__":
    main()
