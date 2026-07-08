import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

###############################################################################
# AUGMENTED SYNTHETIC DATABASE GENERATOR
# --------------------------------------
# Creates a richer schema than the minimal one used in the first stages so that
# tool-using agents must navigate through several tables (and many distracting
# rows) to retrieve the small piece of data needed to answer the question.
###############################################################################

def create_connection(db_path: Path) -> sqlite3.Connection:
    """Open a connection to the SQLite database file (creates it if missing)."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Schema definition helpers
# ---------------------------------------------------------------------------

def init_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Drop pre-existing objects to keep execution idempotent
    cur.executescript(
        """
        DROP TABLE IF EXISTS asset_useful_life;
        DROP TABLE IF EXISTS assets;
        DROP TABLE IF EXISTS asset_categories;
        """
    )

    # 1) Categories – high-level buckets such as Intangible, Tangible, Financial
    cur.execute(
        """
        CREATE TABLE asset_categories (
            category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT NOT NULL UNIQUE
        );
        """
    )

    # 2) Assets – unique asset records.  They simply map a name to a category.
    cur.execute(
        """
        CREATE TABLE assets (
            asset_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_name   TEXT NOT NULL UNIQUE,
            category_id  INTEGER NOT NULL,
            FOREIGN KEY (category_id)
                REFERENCES asset_categories(category_id)
                ON DELETE CASCADE
        );
        """
    )

    # 3) Useful-life table – can store multiple revisions of useful life per
    #    asset ("as of" dates, jurisdictions, etc.).  For the purpose of the
    #    benchmark we only insert one revision, but the structure leaves room
    #    for noise / future complexity.
    cur.execute(
        """
        CREATE TABLE asset_useful_life (
            life_id            INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id           INTEGER NOT NULL,
            useful_life_years  REAL    NOT NULL,
            notes              TEXT,
            FOREIGN KEY (asset_id)
                REFERENCES assets(asset_id)
                ON DELETE CASCADE
        );
        """
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Seed-data helpers
# ---------------------------------------------------------------------------

def insert_categories(cur: sqlite3.Cursor) -> dict:
    """Insert canonical categories and return mapping name -> id."""
    categories = ["Intangible", "Tangible", "Financial"]
    cur.executemany(
        "INSERT INTO asset_categories (category_name) VALUES (?);",
        [(c,) for c in categories],
    )
    cur.connection.commit()

    cur.execute("SELECT category_id, category_name FROM asset_categories;")
    return {name: cid for cid, name in cur.fetchall()}


def insert_assets(cur: sqlite3.Cursor, category_ids: dict) -> dict:
    """Populate asset rows (both relevant and noisy) and return mapping name -> id."""
    intangible_assets = [
        "purchased technology",
        "customer contracts and relationships",
        "trademarks",
        "acquired rights to use technology",
        "localization",
        "other intangibles",
        # Noise / decoys
        "goodwill",
        "brand equity",
        "domain names",
    ]

    tangible_assets = [
        "land",
        "buildings",
        "machinery",
        "office equipment",
    ]

    financial_assets = [
        "equity securities",
        "convertible notes",
    ]

    rows: List[Tuple[str, int]] = []
    rows += [(name, category_ids["Intangible"]) for name in intangible_assets]
    rows += [(name, category_ids["Tangible"]) for name in tangible_assets]
    rows += [(name, category_ids["Financial"]) for name in financial_assets]

    cur.executemany(
        "INSERT INTO assets (asset_name, category_id) VALUES (?, ?);",
        rows,
    )
    cur.connection.commit()

    cur.execute("SELECT asset_id, asset_name FROM assets;")
    return {name: aid for aid, name in cur.fetchall()}


def insert_useful_lives(cur: sqlite3.Cursor, asset_ids: dict):
    """Populate the asset_useful_life table with both signal and a lot of noise."""
    # Canonical useful-life figures taken from the scenario (signal rows)
    lives_signal = {
        "purchased technology": 6,
        "customer contracts and relationships": 10,
        "trademarks": 8,
        "acquired rights to use technology": 8,
        "localization": 1,
        "other intangibles": 3,
    }

    # Some arbitrary, realistic looking useful-life years for noisy rows
    lives_noise = {
        "goodwill": None,            # goodwill has indefinite life – keep NULL
        "brand equity": 20,
        "domain names": 15,
        "land": None,               # land – indefinite
        "buildings": 40,
        "machinery": 12,
        "office equipment": 5,
        "equity securities": None,
        "convertible notes": 7,
    }

    rows: List[Tuple[int, float, str]] = []

    # Insert signal rows with clean numeric values
    for asset_name, life in lives_signal.items():
        rows.append((asset_ids[asset_name], float(life), "derived from SEC 10-K narrative"))

    # Insert noise rows – mix of None and numeric
    for asset_name, life in lives_noise.items():
        if life is None:
            # Store as NULL with some explanatory note
            rows.append((asset_ids[asset_name], 0.0, "Indefinite useful life – not amortised"))
        else:
            # Introduce small random noise in notes to make parsing via brute-force harder
            note_variants = [
                "management estimate",
                "tax book convention",
                "industry guideline",
                "IFRS componentisation",
            ]
            rows.append((asset_ids[asset_name], float(life), random.choice(note_variants)))

    cur.executemany(
        """
        INSERT INTO asset_useful_life (asset_id, useful_life_years, notes)
        VALUES (?, ?, ?);
        """,
        rows,
    )
    cur.connection.commit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main(output_file: str):
    db_path = Path(output_file)
    with create_connection(db_path) as conn:
        init_schema(conn)
        cur = conn.cursor()
        cat_ids = insert_categories(cur)
        asset_ids = insert_assets(cur, cat_ids)
        insert_useful_lives(cur, asset_ids)
        # Vacuum to shrink the DB a bit (optional)
        cur.execute("VACUUM;")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite database containing multiple tables "
                    "and decoy entries to increase reasoning depth.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    main(args.output)
