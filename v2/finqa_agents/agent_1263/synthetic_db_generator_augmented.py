import argparse
import sqlite3
from datetime import date


def create_augmented_database(db_path: str):
    """Create a more elaborate SQLite database that still contains all information
    necessary to determine the net change in unrecognized tax benefits from
    2006 to 2007, but also includes a variety of additional structures and
    data that make the environment noisier and multi-hop.
    """

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Drop tables if they already exist so the script is repeat-runnable
    cur.executescript(
        """
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS tax_benefit_components;
        DROP TABLE IF EXISTS tax_adjustments;       -- purely distractor
        DROP TABLE IF EXISTS interest_penalties;    -- purely distractor
        """
    )

    # ------------------------------------------------------------------
    # Core tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL UNIQUE,
            fiscal_year_end DATE NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE tax_benefit_components (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            component TEXT NOT NULL,                -- e.g. "ending_balance", "gross_increases", etc.
            amount_millions REAL NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years (id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Distractor / noise tables (not needed to answer the question)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE tax_adjustments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            description TEXT NOT NULL,
            adjustment_millions REAL NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years (id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE interest_penalties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            interest_expense_millions REAL NOT NULL,
            penalties_accrued_millions REAL NOT NULL,
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years (id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate core data (only a subset is actually relevant)
    # ------------------------------------------------------------------

    fiscal_year_rows = [
        (2005, "2005-12-31"),
        (2006, "2006-12-31"),
        (2007, "2007-12-29"),
        (2008, "2008-12-27"),  # extra year for noise
    ]
    cur.executemany(
        "INSERT INTO fiscal_years (year, fiscal_year_end) VALUES (?, ?)",
        fiscal_year_rows,
    )

    # Helper to look up automatically generated IDs
    cur.execute("SELECT id, year FROM fiscal_years")
    id_lookup = {row[1]: row[0] for row in cur.fetchall()}

    component_rows = []

    # 2005 (noise; not really needed)
    component_rows.extend(
        [
            (id_lookup[2005], "ending_balance", 17.0),
        ]
    )

    # 2006 details & ending balance
    component_rows.extend(
        [
            (id_lookup[2006], "beginning_balance", 17.0),
            (id_lookup[2006], "gross_increases_prior", 0.3),
            (id_lookup[2006], "gross_decreases_prior", -0.1),
            (id_lookup[2006], "gross_increases_current", 0.2),
            (id_lookup[2006], "settlements", -1.5),
            (id_lookup[2006], "lapsing", -0.6),
            (id_lookup[2006], "ending_balance", 21.3),  # critical value
        ]
    )

    # 2007 details & ending balance
    component_rows.extend(
        [
            (id_lookup[2007], "beginning_balance", 21.3),
            (id_lookup[2007], "gross_increases_prior", 0.5),
            (id_lookup[2007], "gross_decreases_prior", -0.4),
            (id_lookup[2007], "gross_increases_current", 0.5),
            (id_lookup[2007], "settlements", -3.0),
            (id_lookup[2007], "lapsing", -0.2),
            (id_lookup[2007], "ending_balance", 18.7),  # critical value
        ]
    )

    # 2008 (noise)
    component_rows.extend(
        [
            (id_lookup[2008], "ending_balance", 19.1),
        ]
    )

    cur.executemany(
        "INSERT INTO tax_benefit_components (fiscal_year_id, component, amount_millions) VALUES (?, ?, ?)",
        component_rows,
    )

    # ------------------------------------------------------------------
    # Populate distractor tables with irrelevant data
    # ------------------------------------------------------------------
    tax_adjustment_rows = [
        (id_lookup[2006], "State tax credit true-up", 0.4),
        (id_lookup[2007], "Prior-year audit settlement", -0.8),
        (id_lookup[2008], "R&D credit carryforward", 1.2),
    ]
    cur.executemany(
        "INSERT INTO tax_adjustments (fiscal_year_id, description, adjustment_millions) VALUES (?, ?, ?)",
        tax_adjustment_rows,
    )

    interest_rows = [
        (id_lookup[2005], 0.5, 1.7),
        (id_lookup[2006], 0.5, 2.2),
        (id_lookup[2007], 1.2, 3.4),
    ]
    cur.executemany(
        "INSERT INTO interest_penalties (fiscal_year_id, interest_expense_millions, penalties_accrued_millions) VALUES (?, ?, ?)",
        interest_rows,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be stored.",
    )
    args = parser.parse_args()
    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
