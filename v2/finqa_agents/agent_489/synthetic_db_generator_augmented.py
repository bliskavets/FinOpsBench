import argparse
import os
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic DB Generator (Augmented Version)
# ---------------------------------------------------------------------------
# This script creates a richer / noisier SQLite database that still contains
# enough information to derive the required answer (total reserve for
# unfunded commitments in 2008 and 2007) but now hides that information behind
# multiple tables as well as irrelevant distraction rows.
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    """Build an augmented synthetic finance database.

    Schema outline
    --------------
    fiscal_years
        id          INTEGER  PK
        year        INTEGER  UNIQUE

    reserve_types
        id          INTEGER  PK
        type_name   TEXT     UNIQUE   -- e.g. "unfunded_commitments"

    reserve_amounts
        id              INTEGER  PK
        year_id         INTEGER  FK -> fiscal_years(id)
        reserve_type_id INTEGER  FK -> reserve_types(id)
        component       TEXT              -- allows splitting one reserve into sub-components
        amount_millions INTEGER           -- *already* in millions to avoid currency conversion

    The reserve for unfunded commitments for a given year is now the SUM of all
    rows in reserve_amounts whose reserve_type_id corresponds to
    "unfunded_commitments" for that fiscal year.

    Extra, irrelevant rows are added for additional reserve types and years in
    order to increase the search space and create potential traps for an
    autonomous agent.
    """

    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()

        # ------------------------------------------------------------------
        # Drop pre-existing objects so the generator is idempotent.
        # ------------------------------------------------------------------
        cur.executescript(
            """
            DROP TABLE IF EXISTS reserve_amounts;
            DROP TABLE IF EXISTS reserve_types;
            DROP TABLE IF EXISTS fiscal_years;
            """
        )

        # ------------------------------------------------------------------
        # Create tables.
        # ------------------------------------------------------------------
        cur.execute(
            """
            CREATE TABLE fiscal_years (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                year INTEGER NOT NULL UNIQUE
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE reserve_types (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                type_name TEXT NOT NULL UNIQUE
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE reserve_amounts (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                year_id         INTEGER NOT NULL,
                reserve_type_id INTEGER NOT NULL,
                component       TEXT NOT NULL,
                amount_millions INTEGER NOT NULL,
                FOREIGN KEY (year_id) REFERENCES fiscal_years(id),
                FOREIGN KEY (reserve_type_id) REFERENCES reserve_types(id)
            );
            """
        )

        # ------------------------------------------------------------------
        # Populate dimension tables first (years & reserve types).
        # ------------------------------------------------------------------
        years = [2006, 2007, 2008, 2009]  # add some irrelevant years for noise
        cur.executemany("INSERT INTO fiscal_years (year) VALUES (?)", [(y,) for y in years])

        reserve_types = [
            "unfunded_commitments",
            "letters_of_credit",
            "purchase_obligations",
            "capital_expenditures",
        ]
        cur.executemany("INSERT INTO reserve_types (type_name) VALUES (?)", [(rt,) for rt in reserve_types])

        # Helper look-ups to get FK ids quickly
        cur.execute("SELECT id, year FROM fiscal_years")
        year_id_map = {year: _id for _id, year in cur.fetchall()}
        cur.execute("SELECT id, type_name FROM reserve_types")
        type_id_map = {name: _id for _id, name in cur.fetchall()}

        # ------------------------------------------------------------------
        # Insert reserve amounts ‑- split into components to make retrieval a
        # two-hop process (need a SUM).
        # ------------------------------------------------------------------
        rows = []

        # --- Actual data needed for the answer (unfunded commitments) ---
        # 2008 -> total 195 (150 + 45)
        rows += [
            (year_id_map[2008], type_id_map["unfunded_commitments"], "baseline", 150),
            (year_id_map[2008], type_id_map["unfunded_commitments"], "risk_adjustment", 45),
        ]
        # 2007 -> total 95 (55 + 40)
        rows += [
            (year_id_map[2007], type_id_map["unfunded_commitments"], "baseline", 55),
            (year_id_map[2007], type_id_map["unfunded_commitments"], "risk_adjustment", 40),
        ]

        # --- Noise: other reserve types for 2008 & 2007 ---
        rows += [
            (year_id_map[2008], type_id_map["letters_of_credit"], "credit_support", 12),
            (year_id_map[2008], type_id_map["purchase_obligations"], "vendor_contracts", 81),
            (year_id_map[2007], type_id_map["capital_expenditures"], "branch_renovation", 94),
            (year_id_map[2007], type_id_map["letters_of_credit"], "credit_support", 10),
        ]

        # --- Extra noise: years that are irrelevant to the task ---
        rows += [
            (year_id_map[2006], type_id_map["unfunded_commitments"], "baseline", 40),
            (year_id_map[2006], type_id_map["unfunded_commitments"], "risk_adjustment", 20),
            (year_id_map[2009], type_id_map["unfunded_commitments"], "baseline", 210),
            (year_id_map[2009], type_id_map["purchase_obligations"], "vendor_contracts", 110),
        ]

        cur.executemany(
            """
            INSERT INTO reserve_amounts (year_id, reserve_type_id, component, amount_millions)
            VALUES (?, ?, ?, ?)
            """,
            rows,
        )

        conn.commit()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance SQLite DB for the task."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)