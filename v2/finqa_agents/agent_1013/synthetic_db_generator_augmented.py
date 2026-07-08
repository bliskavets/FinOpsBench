import argparse
import sqlite3
from pathlib import Path
from random import uniform, randint, choice

# ------------------------------
# Helper functions for synthetic/random data (noise only)
# ------------------------------

def random_price(base: float, jitter: float = 0.3) -> float:
    """Return *base* plus/minus jitter percentage (30 % by default)."""
    delta = base * jitter
    return round(uniform(base - delta, base + delta), 2)


def create_schema(conn: sqlite3.Connection):
    """Create a richer, more normalized schema than in the simple version."""
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS companies (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            ticker      TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS share_classes (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id      INTEGER NOT NULL REFERENCES companies(id),
            class_symbol    TEXT NOT NULL,   -- e.g. 'A', 'B', 'C'
            UNIQUE(company_id, class_symbol)
        );

        /* Each record represents one fiscal year for one company. */
        CREATE TABLE IF NOT EXISTS fiscal_years (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id  INTEGER NOT NULL REFERENCES companies(id),
            year        INTEGER NOT NULL,
            UNIQUE(company_id, year)
        );

        /* Quarter metadata (independent of pricing). */
        CREATE TABLE IF NOT EXISTS quarters (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id  INTEGER NOT NULL REFERENCES fiscal_years(id),
            quarter_number  INTEGER NOT NULL CHECK(quarter_number BETWEEN 1 AND 4),
            end_date        TEXT NOT NULL,  -- ISO date e.g. '2004-06-30'
            description     TEXT NOT NULL   -- e.g. 'quarter ended June 30'
        );

        /* Aggregated stats per share‐class & quarter. */
        CREATE TABLE IF NOT EXISTS quarter_price_stats (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            share_class_id  INTEGER NOT NULL REFERENCES share_classes(id),
            quarter_id      INTEGER NOT NULL REFERENCES quarters(id),
            high            REAL NOT NULL,
            low             REAL NOT NULL,
            UNIQUE(share_class_id, quarter_id)
        );
        """
    )
    conn.commit()


# ------------------------------
# Data population helpers
# ------------------------------

def insert_company(conn: sqlite3.Connection, name: str, ticker: str) -> int:
    cur = conn.execute(
        "INSERT OR IGNORE INTO companies(name, ticker) VALUES(?, ?)", (name, ticker)
    )
    conn.commit()
    return cur.lastrowid or conn.execute("SELECT id FROM companies WHERE name = ?", (name,)).fetchone()[0]


def insert_share_class(conn: sqlite3.Connection, company_id: int, symbol: str) -> int:
    cur = conn.execute(
        "INSERT OR IGNORE INTO share_classes(company_id, class_symbol) VALUES(?, ?)",
        (company_id, symbol),
    )
    conn.commit()
    return cur.lastrowid or conn.execute(
        "SELECT id FROM share_classes WHERE company_id = ? AND class_symbol = ?",
        (company_id, symbol),
    ).fetchone()[0]


def insert_fiscal_year(conn: sqlite3.Connection, company_id: int, yr: int) -> int:
    cur = conn.execute(
        "INSERT OR IGNORE INTO fiscal_years(company_id, year) VALUES(?, ?)",
        (company_id, yr),
    )
    conn.commit()
    return cur.lastrowid or conn.execute(
        "SELECT id FROM fiscal_years WHERE company_id = ? AND year = ?", (company_id, yr)
    ).fetchone()[0]


def insert_quarter(conn: sqlite3.Connection, fy_id: int, q_num: int, end_date: str, desc_: str) -> int:
    cur = conn.execute(
        """
        INSERT OR IGNORE INTO quarters(fiscal_year_id, quarter_number, end_date, description)
        VALUES(?, ?, ?, ?)
        """,
        (fy_id, q_num, end_date, desc_),
    )
    conn.commit()
    return cur.lastrowid or conn.execute(
        "SELECT id FROM quarters WHERE fiscal_year_id = ? AND quarter_number = ?",
        (fy_id, q_num),
    ).fetchone()[0]


def insert_quarter_price_stat(
    conn: sqlite3.Connection, share_cl_id: int, q_id: int, high: float, low: float
):
    conn.execute(
        """
        INSERT OR REPLACE INTO quarter_price_stats(share_class_id, quarter_id, high, low)
        VALUES(?, ?, ?, ?)
        """,
        (share_cl_id, q_id, high, low),
    )


# ------------------------------
# Actual population according to scenario (plus distractions)
# ------------------------------

def populate_primary_company(conn: sqlite3.Connection):
    """Insert the company described in the narrative with correct 2004 data."""
    comp_id = insert_company(conn, "Registrant Corp.", "RCO")

    # Define share classes A, B, C
    class_a_id = insert_share_class(conn, comp_id, "A")
    class_b_id = insert_share_class(conn, comp_id, "B")
    class_c_id = insert_share_class(conn, comp_id, "C")

    # Populate fiscal years 2003–2005 to add complexity
    for yr in (2003, 2004, 2005):
        fy_id = insert_fiscal_year(conn, comp_id, yr)
        # quarter end dates map
        end_dates = {
            1: f"{yr}-03-31",
            2: f"{yr}-06-30",
            3: f"{yr}-09-30",
            4: f"{yr}-12-31",
        }
        descriptions = {
            1: "quarter ended March 31",
            2: "quarter ended June 30",
            3: "quarter ended September 30",
            4: "quarter ended December 31",
        }
        # numeric data for Class A pulled from scenario for 2003 & 2004, random for 2005
        scenario_high_low = {
            2004: {1: (13.12, 9.89), 2: (16.00, 11.13), 3: (15.85, 13.10), 4: (18.75, 15.19)},
            2003: {1: (5.94, 3.55), 2: (9.90, 5.41), 3: (11.74, 8.73), 4: (12.00, 9.59)},
        }
        for q in range(1, 5):
            q_id = insert_quarter(conn, fy_id, q, end_dates[q], descriptions[q])
            if yr in scenario_high_low:
                high, low = scenario_high_low[yr][q]
            else:
                base = 20 + randint(-5, 5)
                low = random_price(base, 0.15)
                high = random_price(low * 1.2, 0.15)
            # Insert stats for Class A (truthful)
            insert_quarter_price_stat(conn, class_a_id, q_id, high, low)
            # Insert distracting stats for B & C — purely synthetic
            for sid in (class_b_id, class_c_id):
                insert_quarter_price_stat(
                    conn,
                    sid,
                    q_id,
                    random_price(high),
                    random_price(low),
                )
    conn.commit()


def populate_noise_company(conn: sqlite3.Connection):
    """Insert another company with random data to create additional noise."""
    comp_id = insert_company(conn, "Filler Industries", "FILL")
    class_common = insert_share_class(conn, comp_id, "COM")
    for yr in range(2002, 2006):
        fy_id = insert_fiscal_year(conn, comp_id, yr)
        for q in range(1, 5):
            q_id = insert_quarter(
                conn,
                fy_id,
                q,
                f"{yr}-{str(q*3).zfill(2)}-28",  # approximate month end
                f"quarter ended month {q*3}",
            )
            base = 10 + randint(-3, 3)
            low = random_price(base, 0.3)
            high = random_price(low * 1.4, 0.25)
            insert_quarter_price_stat(conn, class_common, q_id, high, low)
    conn.commit()


# ------------------------------
# Entry-point
# ------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB with richer schema & noise."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh

    with sqlite3.connect(db_path) as conn:
        create_schema(conn)
        populate_primary_company(conn)
        populate_noise_company(conn)

    print(f"Augmented synthetic finance database created at {db_path.resolve()}")


if __name__ == "__main__":
    main()
