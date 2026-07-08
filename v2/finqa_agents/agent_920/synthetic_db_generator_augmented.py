import argparse
import sqlite3
from pathlib import Path

###############################################################################
# Synthetic DB (augmented & more distracting)
###############################################################################

"""The augmented schema intentionally scatters the Asset-Retirement-Obligation
(ARO) numbers across multiple related tables and versions in order to force an
LLM-agent to traverse a longer reasoning chain.

Schema overview (primary-key columns are marked with «PK»):

1. fiscal_year              – «PK» id, year (UNIQUE)
2. balance_reference_point  – «PK» code  ('SOY' / 'EOY'), description
3. aro_balance              – «PK» id
                                 fiscal_year_id   → fiscal_year.id (FK)
                                 reference_code   → balance_reference_point.code (FK)
                                 amount_million   REAL
                                 version          TEXT   -- e.g. 'audited', 'prelim'
                                 source_doc       TEXT   -- arbitrary string

4. liability_category       – «PK» id, name        (only for noise)
5. other_liability_balance  – id, liability_category_id (FK), fiscal_year_id (FK),
                              reference_code (FK), amount_million  (pure noise)
"""

###############################################################################
# Data helpers
###############################################################################

audited_aro_values = {
    # (fiscal_year, SOY, EOY)
    2007: (1040.0, 1134.0),
    2008: (1134.0, 965.0),
    2009: (965.0, 1102.0),
}

# Additional "preliminary" or "management-estimate" figures to add clutter
prelim_aro_offsets = {
    2008: (+6.0, +15.0),   # SOY = 1134+6, EOY = 965+15  → meaningless
    2007: (-10.0, -8.0),
}

###############################################################################
# Build DB
###############################################################################

def create_augmented_db(db_path: str) -> None:
    # Ensure parent directory exists
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Core tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS fiscal_year (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS balance_reference_point (
            code        TEXT PRIMARY KEY,        -- 'SOY' or 'EOY'
            description TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS aro_balance (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id  INTEGER NOT NULL,
            reference_code  TEXT    NOT NULL,
            amount_million  REAL    NOT NULL,
            version         TEXT    NOT NULL,     -- 'audited', 'prelim', etc.
            source_doc      TEXT,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_year(id),
            FOREIGN KEY (reference_code)  REFERENCES balance_reference_point(code)
        );

        -- distracting but irrelevant tables ---------------------------------
        CREATE TABLE IF NOT EXISTS liability_category (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS other_liability_balance (
            id                   INTEGER PRIMARY KEY AUTOINCREMENT,
            liability_category_id INTEGER NOT NULL,
            fiscal_year_id        INTEGER NOT NULL,
            reference_code        TEXT    NOT NULL,
            amount_million        REAL    NOT NULL,
            FOREIGN KEY (liability_category_id) REFERENCES liability_category(id),
            FOREIGN KEY (fiscal_year_id)        REFERENCES fiscal_year(id),
            FOREIGN KEY (reference_code)        REFERENCES balance_reference_point(code)
        );
        """
    )

    # ------------------------------------------------------------------
    # Static reference data
    # ------------------------------------------------------------------
    cur.executemany(
        "INSERT OR IGNORE INTO balance_reference_point (code, description) VALUES (?, ?);",
        [
            ("SOY", "Start of fiscal year"),
            ("EOY", "End of fiscal year"),
        ],
    )

    # fiscal_year rows
    for yr in {2007, 2008, 2009, 2010}:  # 2010 is pure distraction
        cur.execute("INSERT OR IGNORE INTO fiscal_year (year) VALUES (?);", (yr,))

    # ------------------------------------------------------------------
    # Populate ARO balances (audited + preliminary versions)
    # ------------------------------------------------------------------
    for yr, (soy_val, eoy_val) in audited_aro_values.items():
        fy_id = cur.execute("SELECT id FROM fiscal_year WHERE year = ?;", (yr,)).fetchone()[0]
        cur.executemany(
            """INSERT INTO aro_balance
                 (fiscal_year_id, reference_code, amount_million, version, source_doc)
               VALUES (?, ?, ?, ?, ?);""",
            [
                (fy_id, "SOY", soy_val, "audited", "10-K"),
                (fy_id, "EOY", eoy_val, "audited", "10-K"),
            ],
        )

    # Preliminary / management-estimate numbers for noise
    for yr, (soy_offset, eoy_offset) in prelim_aro_offsets.items():
        fy_id = cur.execute("SELECT id FROM fiscal_year WHERE year = ?;", (yr,)).fetchone()[0]
        base_soy, base_eoy = audited_aro_values[yr]
        cur.executemany(
            "INSERT INTO aro_balance (fiscal_year_id, reference_code, amount_million, version, source_doc) VALUES (?, ?, ?, ?, ?);",
            [
                (fy_id, "SOY", base_soy + soy_offset, "prelim", "internal-memo"),
                (fy_id, "EOY", base_eoy + eoy_offset, "prelim", "internal-memo"),
            ],
        )

    # ------------------------------------------------------------------
    # Populate OTHER liability tables (pure distraction)
    # ------------------------------------------------------------------
    cur.execute("INSERT OR IGNORE INTO liability_category (name) VALUES (?), (?), (?);",
                ("Environmental Reserve", "Legal Contingencies", "Deferred Tax"))

    # Generate some dummy balances
    liability_ids = [row[0] for row in cur.execute("SELECT id FROM liability_category;")]
    fiscal_year_ids = [row[0] for row in cur.execute("SELECT id FROM fiscal_year;")]

    import random
    random.seed(42)

    for fy in fiscal_year_ids:
        for ref_code in ("SOY", "EOY"):
            for lid in liability_ids:
                amount = round(random.uniform(50, 300), 1)
                cur.execute(
                    "INSERT INTO other_liability_balance (liability_category_id, fiscal_year_id, reference_code, amount_million) VALUES (?, ?, ?, ?);",
                    (lid, fy, ref_code, amount),
                )

    # ------------------------------------------------------------------
    conn.commit()
    conn.close()

###############################################################################
# CLI entry-point
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an *augmented* synthetic finance SQLite database for the ARO task",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite file will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
