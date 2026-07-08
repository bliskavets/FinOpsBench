import argparse
import random
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Synthetic data definition helpers
# ---------------------------------------------------------------------------

def _define_components() -> List[Tuple[str, str]]:
    """Return a hard-coded list of (component_name, description)."""
    return [
        ("beginning_balance", "Balance at the beginning of the fiscal year"),
        (
            "inc_prior_year",
            "Increases related to tax positions taken during a prior year",
        ),
        (
            "dec_prior_year",
            "Decreases related to tax positions taken during a prior year",
        ),
        (
            "inc_current_year",
            "Increases related to tax positions taken during the current year",
        ),
        (
            "dec_settlements",
            "Decreases related to settlements with taxing authorities",
        ),
        (
            "dec_expiration",
            "Decreases related to expiration of statute of limitations",
        ),
        ("ending_balance", "Balance at the end of the fiscal year"),
        (
            "misc_adjustment",
            "A fabricated component that is irrelevant for the current question",
        ),
    ]


# Ground-truth values for the years we care about (must be correct)
GROUND_TRUTH = {
    2012: {
        "beginning_balance": 1375,
        "inc_prior_year": 340,
        "dec_prior_year": -107,
        "inc_current_year": 467,
        "dec_settlements": -3,
        "dec_expiration": -10,
        "ending_balance": 2062,
    },
    2011: {
        "beginning_balance": 943,
        "inc_prior_year": 49,
        "dec_prior_year": -39,
        "inc_current_year": 425,
        "dec_settlements": 0,
        "dec_expiration": -3,
        "ending_balance": 1375,
    },
    2010: {
        "beginning_balance": 971,
        "inc_prior_year": 61,
        "dec_prior_year": -224,
        "inc_current_year": 240,
        "dec_settlements": -102,
        "dec_expiration": -3,
        "ending_balance": 943,
    },
}


# Years outside the ground-truth set (noise) ---------------------------------------------------
NOISE_YEARS = list(range(2005, 2015 + 1))
for yr in list(GROUND_TRUTH.keys()):
    if yr in NOISE_YEARS:
        NOISE_YEARS.remove(yr)


def _generate_noise_value(component: str) -> float:
    """Return a pseudo-random value for distracting rows."""
    base = random.randint(500, 2500)
    if component.startswith("dec_"):
        # Decrease components are usually negative and smaller in magnitude
        return -random.randint(1, 400)
    return float(base)


def _create_tables(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Master component list
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS components (
            component_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            description TEXT
        );
        """
    )

    # Each value becomes a separate row → vertical schema
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tax_benefit_values (
            year INTEGER NOT NULL,
            component_id INTEGER NOT NULL,
            value REAL NOT NULL,
            FOREIGN KEY (component_id) REFERENCES components(component_id)
        );
        """
    )

    # Some unrelated finance table to mislead potential agents
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS economic_indicators (
            year INTEGER PRIMARY KEY,
            gdp_growth REAL,
            inflation REAL,
            unemployment_rate REAL
        );
        """
    )
    conn.commit()


def _populate_components(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executemany(
        "INSERT OR IGNORE INTO components(name, description) VALUES(?, ?);",
        _define_components(),
    )
    conn.commit()


def _get_component_id(conn: sqlite3.Connection, name: str) -> int:
    cur = conn.cursor()
    cur.execute("SELECT component_id FROM components WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Component '{name}' not found in DB (this should not happen)")
    return int(row[0])


def _populate_tax_benefit_values(conn: sqlite3.Connection):
    cur = conn.cursor()

    # First insert ground-truth rows exactly as per scenario table
    for year, comp_mapping in GROUND_TRUTH.items():
        for comp_name, val in comp_mapping.items():
            comp_id = _get_component_id(conn, comp_name)
            cur.execute(
                "INSERT INTO tax_benefit_values(year, component_id, value) VALUES(?, ?, ?);",
                (year, comp_id, float(val)),
            )

    # Insert distracting noise for unrelated years/components
    component_names = [c[0] for c in _define_components()]
    for year in NOISE_YEARS:
        for comp_name in component_names:
            # Ensure we do not duplicate ground-truth rows if the component was already inserted
            if year in GROUND_TRUTH and comp_name in GROUND_TRUTH[year]:
                continue
            comp_id = _get_component_id(conn, comp_name)
            val = _generate_noise_value(comp_name)
            cur.execute(
                "INSERT INTO tax_benefit_values(year, component_id, value) VALUES(?, ?, ?);",
                (year, comp_id, val),
            )
    conn.commit()


def _populate_economic_indicators(conn: sqlite3.Connection):
    cur = conn.cursor()
    for year in range(2005, 2016):
        cur.execute(
            "INSERT OR IGNORE INTO economic_indicators(year, gdp_growth, inflation, unemployment_rate) VALUES(?, ?, ?, ?);",
            (
                year,
                round(random.uniform(-3, 5), 2),
                round(random.uniform(0, 5), 2),
                round(random.uniform(3, 12), 1),
            ),
        )
    conn.commit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database with added complexity."
    )
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the sqlite DB will be stored."
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        _create_tables(conn)
        _populate_components(conn)
        _populate_tax_benefit_values(conn)
        _populate_economic_indicators(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()