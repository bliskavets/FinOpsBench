import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Dict

############################################################
# Helper functions                                          #
############################################################

def create_connection(db_path: Path) -> sqlite3.Connection:
    """Create (or open) the SQLite database at *db_path*."""
    return sqlite3.connect(db_path)


def exec_script(conn: sqlite3.Connection, script: str):
    """Run a multi-statement SQL script and commit."""
    conn.executescript(script)
    conn.commit()

############################################################
# Schema definition                                         #
############################################################

_SCHEMA_SQL = """
DROP TABLE IF EXISTS warranty_reserve_movements;
DROP TABLE IF EXISTS years;
DROP TABLE IF EXISTS product_lines;
DROP TABLE IF EXISTS warranty_claim_detail;

CREATE TABLE years (
    year        INTEGER PRIMARY KEY,
    notes       TEXT
);

-- Each row represents *one* movement that influences the reserve.
CREATE TABLE warranty_reserve_movements (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    year            INTEGER NOT NULL,
    sequence        INTEGER NOT NULL,
    movement_type   TEXT NOT NULL,
    amount          REAL NOT NULL,
    FOREIGN KEY(year) REFERENCES years(year)
);

-- Distraction / noise tables -------------------------------------------
CREATE TABLE product_lines (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE warranty_claim_detail (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_reference  TEXT NOT NULL,
    product_line_id  INTEGER NOT NULL,
    year             INTEGER NOT NULL,
    amount           REAL NOT NULL,
    resolved         INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY(product_line_id) REFERENCES product_lines(id),
    FOREIGN KEY(year)            REFERENCES years(year)
);
"""

############################################################
# Seed helpers                                              #
############################################################

def seed_years(cur: sqlite3.Cursor, years: List[int]):
    for y in years:
        cur.execute("INSERT INTO years(year, notes) VALUES (?, ?)", (y, f"Fiscal year {y}"))


def seed_warranty_movements(cur: sqlite3.Cursor):
    """Insert movements for the years we care about (truth) plus noisy years."""

    # Ground-truth data needed to answer the question --------------------
    truth_data: Dict[int, List[Dict]] = {
        2009: [
            {"sequence": 1, "movement_type": "balance_start", "amount": 540.0},
            {"sequence": 2, "movement_type": "warranty_expense", "amount": 5033.0},
            {"sequence": 3, "movement_type": "warranty_claims", "amount": -4969.0},
            {"sequence": 4, "movement_type": "balance_end", "amount": 604.0},
        ],
        2010: [
            {"sequence": 1, "movement_type": "balance_start", "amount": 604.0},
            {"sequence": 2, "movement_type": "warranty_expense", "amount": 9351.0},
            {"sequence": 3, "movement_type": "warranty_claims", "amount": -8882.0},
            {"sequence": 4, "movement_type": "business_acquisitions", "amount": 990.0},
            {"sequence": 5, "movement_type": "balance_end", "amount": 2063.0},
        ],
    }

    for year, movements in truth_data.items():
        for mv in movements:
            cur.execute(
                """
                INSERT INTO warranty_reserve_movements(year, sequence, movement_type, amount)
                VALUES (?, ?, ?, ?)
                """,
                (year, mv["sequence"], mv["movement_type"], mv["amount"]),
            )

    # -------------------------------------------------------------------
    # Add noise for additional years so the optimal path requires focus
    # -------------------------------------------------------------------
    noise_years = [2008, 2011, 2012]
    for year in noise_years:
        seq = 1
        opening = random.randint(400, 800)  # opening balance
        cur.execute(
            "INSERT INTO warranty_reserve_movements(year, sequence, movement_type, amount) VALUES (?, ?, ?, ?)",
            (year, seq, "balance_start", float(opening)),
        )
        seq += 1
        # generate between 3 and 7 random movements
        for _ in range(random.randint(3, 7)):
            mv_type = random.choice([
                "warranty_expense",
                "warranty_claims",
                "business_acquisitions",
            ])
            amount = random.uniform(200.0, 5000.0)
            if mv_type == "warranty_claims":
                amount = -amount
            cur.execute(
                "INSERT INTO warranty_reserve_movements(year, sequence, movement_type, amount) VALUES (?, ?, ?, ?)",
                (year, seq, mv_type, round(amount, 2)),
            )
            seq += 1

        # Determine closing balance by summing *amount* column only --------
        total_movements = cur.execute(
            "SELECT amount FROM warranty_reserve_movements WHERE year = ?",
            (year,),
        ).fetchall()
        closing = sum(val[0] for val in total_movements)  # val[0] is amount

        cur.execute(
            "INSERT INTO warranty_reserve_movements(year, sequence, movement_type, amount) VALUES (?, ?, ?, ?)",
            (year, seq, "balance_end", round(closing, 2)),
        )


def seed_product_lines(cur: sqlite3.Cursor):
    for name in ["Engines", "Gearboxes", "Hydraulics", "Electronics"]:
        cur.execute("INSERT INTO product_lines(name) VALUES (?)", (name,))


def seed_warranty_claim_details(cur: sqlite3.Cursor):
    product_ids = [r[0] for r in cur.execute("SELECT id FROM product_lines").fetchall()]
    years = [2008, 2009, 2010, 2011, 2012]
    for _ in range(100):
        ref = f"CLM{random.randint(10000, 99999)}"
        pl_id = random.choice(product_ids)
        year = random.choice(years)
        amount = round(random.uniform(100.0, 10000.0), 2)
        resolved = random.choice([0, 1])
        cur.execute(
            """
            INSERT INTO warranty_claim_detail(
                claim_reference, product_line_id, year, amount, resolved
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (ref, pl_id, year, amount, resolved),
        )

############################################################
# Main entry point                                          #
############################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite DB for the warranty-reserve scenario."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite DB file that will be created.",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()  # start fresh each invocation

    with create_connection(db_path) as conn:
        exec_script(conn, _SCHEMA_SQL)
        cur = conn.cursor()

        # 1️⃣  Seed core tables -------------------------------------------------------
        seed_years(cur, [2008, 2009, 2010, 2011, 2012])
        seed_warranty_movements(cur)

        # 2️⃣  Seed distraction tables ----------------------------------------------
        seed_product_lines(cur)
        seed_warranty_claim_details(cur)

        conn.commit()

    print(f"Augmented synthetic DB generated at: {db_path}")


if __name__ == "__main__":
    main()
