import argparse
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates an *augmented* synthetic SQLite database that models the revenue
variance disclosure in a more realistic (and noisy) relational schema
than the minimal database used in the earlier steps.

Schema
------
1) revenue_categories
    id            INTEGER  PRIMARY KEY
    name          TEXT     UNIQUE NOT NULL   -- e.g. "Base Revenue"
    segment       TEXT                   -- Retail / Transmission / Other / Wholesale

2) revenue_variances
    id            INTEGER  PRIMARY KEY AUTOINCREMENT
    category_id   INTEGER  NOT NULL       -- FK → revenue_categories(id)
    fiscal_year   INTEGER  NOT NULL       -- e.g. 2007 (variance *for* that year)
    amount_millions REAL   NOT NULL       -- variance amount (±)

   FOREIGN KEY(category_id) REFERENCES revenue_categories(id)

Rationale for the augmented structure
------------------------------------
*   The information required for the task (the 2007 variance amounts for
    the two *retail* line-items) now lives two hops away: the agent must
    (i) locate the category IDs and then (ii) query the variance table.
*   Additional categories and multiple fiscal-year rows introduce
    distractors that can lure a poorly-designed agent onto the wrong
    reasoning path.
"""

# ---------------------------------------------------------------------------
# Data to populate the tables
# ---------------------------------------------------------------------------

CATEGORIES = [
    # (id,                name,                        segment)
    (1, "Base Revenue",              "Retail"),
    (2, "Volume/Weather",            "Retail"),
    (3, "Transmission Revenue",      "Transmission"),
    (4, "Transmission Equalization", "Transmission"),
    (5, "Reserve Equalization",      "Transmission"),
    (6, "Attala Costs",              "Other"),
    (7, "Other",                     "Other"),
    # Irrelevant / decoy categories
    (8, "Joint Sales Profit",        "Wholesale"),
    (9, "Capacity Revenue MEAM",     "Wholesale"),
]

# Variance amounts (in millions) – only 2007 figures from the disclosure
# are *informative* for the task.  Additional rows for 2006 and random
# noise for other categories/year pairs add complexity.
VARIANCES_2007 = {
    "Base Revenue": 7.9,
    "Volume/Weather": 4.5,
    "Transmission Revenue": 4.1,
    "Transmission Equalization": 4.0,
    "Reserve Equalization": 3.8,
    "Attala Costs": -10.2,
    "Other": 6.7,
    # Noise – not present in the original table but good for distraction
    "Joint Sales Profit": -2.3,
    "Capacity Revenue MEAM": -1.1,
}

# For 2006 we record zeros (no prior-year variance information needed).
VARIANCES_2006_DEFAULT = 0.0

# Additional random noise years (2005 & 2008)
EXTRA_YEARS_NOISE = {
    2005: {
        "Base Revenue": 1.2,
        "Volume/Weather": -0.8,
        "Joint Sales Profit": 0.5,
    },
    2008: {
        "Reserve Equalization": 2.2,
        "Other": -3.1,
        "Capacity Revenue MEAM": 4.0,
    },
}


# ---------------------------------------------------------------------------
# Database generation routine
# ---------------------------------------------------------------------------

def generate_database(db_path: Path) -> None:
    """Create the augmented SQLite database at *db_path*."""

    # Ensure directory exists & remove any pre-existing file
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Create tables
    cur.execute(
        """
        CREATE TABLE revenue_categories (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL,
            segment TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE revenue_variances (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id     INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            amount_millions REAL NOT NULL,
            FOREIGN KEY(category_id) REFERENCES revenue_categories(id)
        );
        """
    )

    # Insert category rows
    cur.executemany(
        "INSERT INTO revenue_categories (id, name, segment) VALUES (?, ?, ?);",
        CATEGORIES,
    )

    # Helper: insert variance row
    def add_variance(cat_name: str, year: int, amt: float):
        cur.execute(
            "SELECT id FROM revenue_categories WHERE name = ?;",
            (cat_name,),
        )
        cat_id_row = cur.fetchone()
        assert cat_id_row is not None, f"Unknown category '{cat_name}'"
        cur.execute(
            """
            INSERT INTO revenue_variances (category_id, fiscal_year, amount_millions)
            VALUES (?, ?, ?);
            """,
            (cat_id_row[0], year, amt),
        )

    # Populate 2007 variances
    for cat, amt in VARIANCES_2007.items():
        add_variance(cat, 2007, amt)

    # Populate 2006 with default zeros (to mirror a prior-year comparison)
    for cat_id, name, _ in CATEGORIES:
        add_variance(name, 2006, VARIANCES_2006_DEFAULT)

    # Populate noise years
    for year, mapping in EXTRA_YEARS_NOISE.items():
        for cat, amt in mapping.items():
            add_variance(cat, year, amt)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate the augmented synthetic finance SQLite database."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()

    generate_database(Path(args.output))


if __name__ == "__main__":
    main()
