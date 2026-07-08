import argparse
import random
import sqlite3
from pathlib import Path

"""
synthetic_db_generator_augmented.py
-----------------------------------
Creates a *richer* SQLite database that extends the minimal schema used in
`synthetic_db_generator.py`.  The aim is to make the data model more
realistic – and therefore harder for an agent to navigate – while still
preserving a clean path to the figures required to answer the question:

    "How bigger are the additions in comparison with the deductions during 2009?"

Major changes compared to the initial (simple) schema:

1. Normalisation – three tables instead of one:
      • fiscal_year              (id, calendar_year)
      • depreciation_category     (id, name)
      • depreciation_entry        (year_id, category_id, amount, unit, remarks)

2. Distraction data – we insert several additional categories (e.g. ‘impairments’)
   and multiple fiscal years that are irrelevant to the final computation.

3. Irrelevant but plausible auxiliary tables (e.g. `property_disposals`) are
   created to add more noise to the schema.

The *true* numbers that matter for the evaluation are:

    2009  | additions  | 108 261 (thousand USD)
    2009  | deductions |  11 144 (thousand USD)

All monetary figures are stored as positive integers; the `unit` column makes
it explicit that the values are in thousands of USD.
"""

# ---------------------------------------------------------------------------
# Synthetic data
# ---------------------------------------------------------------------------
YEARS = [2006, 2007, 2008, 2009, 2010, 2011]

# Primary categories we genuinely care about
CATEGORIES = {
    "additions": {
        2008: 103_698,
        2009: 108_261,
        2010: 108_261,  # copied from source schedule – still realistic
    },
    "deductions": {
        2008: 11_869,
        2009: 11_144,
        2010: 11_144,
    },
}

# Extra categories to increase complexity
EXTRA_CATEGORIES = [
    "impairments",
    "recoveries",
    "maintenance_capex",
]

# Random value generator for the noise categories
def _random_amount() -> int:
    return random.randint(1_000, 250_000)


def create_db(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(path) as conn:
        cur = conn.cursor()

        # Enable FK constraints
        cur.execute("PRAGMA foreign_keys = ON;")

        # -------------------------------------------------------------------
        # Schema definition (drop old if exists to keep script idempotent)
        # -------------------------------------------------------------------
        cur.executescript(
            """
            DROP TABLE IF EXISTS property_disposals;
            DROP TABLE IF EXISTS depreciation_entry;
            DROP TABLE IF EXISTS fiscal_year;
            DROP TABLE IF EXISTS depreciation_category;
            """
        )

        cur.executescript(
            """
            CREATE TABLE fiscal_year (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                calendar_year  INTEGER NOT NULL UNIQUE
            );

            CREATE TABLE depreciation_category (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                name  TEXT NOT NULL UNIQUE
            );

            CREATE TABLE depreciation_entry (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                year_id      INTEGER NOT NULL REFERENCES fiscal_year(id),
                category_id  INTEGER NOT NULL REFERENCES depreciation_category(id),
                amount       INTEGER NOT NULL,   -- always positive integer
                unit         TEXT NOT NULL DEFAULT 'thousand_usd',
                remarks      TEXT
            );

            -- completely irrelevant distraction table
            CREATE TABLE property_disposals (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                year_id      INTEGER NOT NULL REFERENCES fiscal_year(id),
                property_id  TEXT,
                sale_price   INTEGER,
                currency     TEXT DEFAULT 'USD'
            );
            """
        )

        # -------------------------------------------------------------------
        # Populate reference tables
        # -------------------------------------------------------------------
        cur.executemany("INSERT INTO fiscal_year (calendar_year) VALUES (?);", [(y,) for y in YEARS])

        all_categories = list(CATEGORIES.keys()) + EXTRA_CATEGORIES
        cur.executemany(
            "INSERT INTO depreciation_category (name) VALUES (?);",
            [(n,) for n in all_categories],
        )

        # Build helper dicts for FK look-ups
        cur.execute("SELECT id, calendar_year FROM fiscal_year;")
        year_id_by_year = {row[1]: row[0] for row in cur.fetchall()}

        cur.execute("SELECT id, name FROM depreciation_category;")
        cat_id_by_name = {row[1]: row[0] for row in cur.fetchall()}

        # -------------------------------------------------------------------
        # Insert *true* figures for additions & deductions
        # -------------------------------------------------------------------
        rows = []
        for cat_name, mapping in CATEGORIES.items():
            for yr, amt in mapping.items():
                rows.append(
                    (
                        year_id_by_year[yr],
                        cat_id_by_name[cat_name],
                        amt,
                        "thousand_usd",
                        f"Synthetic source value for {cat_name} {yr}",
                    )
                )
        cur.executemany(
            """
            INSERT INTO depreciation_entry (year_id, category_id, amount, unit, remarks)
            VALUES (?, ?, ?, ?, ?);
            """,
            rows,
        )

        # -------------------------------------------------------------------
        # Insert random noise data for extra categories & years
        # -------------------------------------------------------------------
        noise_rows = []
        for cat in EXTRA_CATEGORIES:
            for yr in YEARS:
                # Ensure we do not duplicate already inserted rows for 2009 etc.
                noise_rows.append(
                    (
                        year_id_by_year[yr],
                        cat_id_by_name[cat],
                        _random_amount(),
                        "thousand_usd",
                        "Automatically generated noise value",
                    )
                )
        cur.executemany(
            "INSERT INTO depreciation_entry (year_id, category_id, amount, unit, remarks) VALUES (?, ?, ?, ?, ?);",
            noise_rows,
        )

        # Dummy data for the distraction table
        disposal_rows = []
        for yr in YEARS:
            for i in range(3):
                disposal_rows.append(
                    (
                        year_id_by_year[yr],
                        f"PROP-{yr}-{i}",
                        _random_amount() * 10,  # sale price in full USD thousands
                        "USD",
                    )
                )
        cur.executemany(
            "INSERT INTO property_disposals (year_id, property_id, sale_price, currency) VALUES (?, ?, ?, ?);",
            disposal_rows,
        )

        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written.",
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()
