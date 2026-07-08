import argparse
import sqlite3
from random import randint, choice, seed

# ---------------------------------------------------------------------------
# Synthetic (AUGMENTED) database generator – **FIXED VERSION**
# ---------------------------------------------------------------------------
# Bug-fix explanation
# -------------------
# Earlier version attempted to reference the period label ``balance at january 1
# 2010`` *before* guaranteeing that such a record existed in the ``periods``
# table – leading to a RuntimeError.  The code below ensures that any *extra*
# period labels (currently only that one) are created **first**, *then* looked
# up, eliminating the failure path.
# ---------------------------------------------------------------------------


def create_schema(cur: sqlite3.Cursor):
    # Drop anything that might already exist so that the generator is idempotent.
    for tbl in ("amounts", "periods", "categories", "facilities"):
        cur.execute(f"DROP TABLE IF EXISTS {tbl};")

    # Dimension tables
    cur.execute(
        """
        CREATE TABLE facilities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE periods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT UNIQUE NOT NULL,   -- e.g. "balance at december 31 2011"
            year INTEGER NOT NULL,
            period_type TEXT NOT NULL     -- "balance" or "movement"
        );
        """
    )

    # Fact table
    cur.execute(
        """
        CREATE TABLE amounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_id INTEGER NOT NULL,
            category_id INTEGER NOT NULL,
            period_id INTEGER NOT NULL,
            amount INTEGER NOT NULL,              -- signed integer, millions
            FOREIGN KEY (facility_id) REFERENCES facilities(id),
            FOREIGN KEY (category_id) REFERENCES categories(id),
            FOREIGN KEY (period_id)   REFERENCES periods(id)
        );
        """
    )


# ---------------------------------------------------------------------------
# Dimension loaders
# ---------------------------------------------------------------------------


def insert_dimensions(cur: sqlite3.Cursor):
    # Facilities
    facilities = ["Avondale", "Newport News", "Pascagoula"]
    cur.executemany("INSERT INTO facilities (name) VALUES (?);", [(f,) for f in facilities])

    # Categories (relevant + decoys)
    categories = [
        "employee compensation",
        "other accruals",
        "total",
        "marketing expense",
        "logistics cost",
        "R&D outlay",
    ]
    cur.executemany("INSERT INTO categories (name) VALUES (?);", [(c,) for c in categories])

    # Periods for 2009-2012 – balances & generic movements
    period_rows = []
    for yr in range(2009, 2013):
        # Balance year-end
        period_rows.append((f"balance at december 31 {yr}", yr, "balance"))
        # Movements
        period_rows.append((f"payments {yr}", yr, "movement"))
        period_rows.append((f"adjustments {yr}", yr, "movement"))
        period_rows.append((f"accrual established {yr}", yr, "movement"))
    cur.executemany("INSERT INTO periods (label, year, period_type) VALUES (?,?,?);", period_rows)

    # EXTRA period required only for our factual data – January 1 2010 balance.
    cur.execute(
        "INSERT OR IGNORE INTO periods (label, year, period_type) VALUES (?,?,?);",
        ("balance at january 1 2010", 2010, "balance"),
    )


# ---------------------------------------------------------------------------
# Helper – fetch foreign-key IDs
# ---------------------------------------------------------------------------


def _get_id(cur: sqlite3.Cursor, table: str, name: str) -> int:
    if table == "periods":
        cur.execute("SELECT id FROM periods WHERE label = ?", (name,))
    else:
        cur.execute(f"SELECT id FROM {table} WHERE name = ?", (name,))
    row = cur.fetchone()
    if row is None:
        raise RuntimeError(f"Value '{name}' not found in table {table}.")
    return row[0]


# ---------------------------------------------------------------------------
# Insert FACTUAL Avondale data
# ---------------------------------------------------------------------------

def insert_avondale_real_data(cur: sqlite3.Cursor):
    fac_id = _get_id(cur, "facilities", "Avondale")

    # Category IDs we care about
    cat_emp = _get_id(cur, "categories", "employee compensation")
    cat_other = _get_id(cur, "categories", "other accruals")
    cat_total = _get_id(cur, "categories", "total")

    # Lambda helper for periods
    pid = lambda lbl: _get_id(cur, "periods", lbl)

    rows = [
        # Opening balance 1-Jan-2010
        (fac_id, cat_emp, pid("balance at january 1 2010"), 0),
        (fac_id, cat_other, pid("balance at january 1 2010"), 0),
        (fac_id, cat_total, pid("balance at january 1 2010"), 0),

        # 2010 accrual established
        (fac_id, cat_emp, pid("accrual established 2010"), 27),
        (fac_id, cat_other, pid("accrual established 2010"), 39),
        (fac_id, cat_total, pid("accrual established 2010"), 66),

        # Balance 31-Dec-2010
        (fac_id, cat_emp, pid("balance at december 31 2010"), 27),
        (fac_id, cat_other, pid("balance at december 31 2010"), 39),
        (fac_id, cat_total, pid("balance at december 31 2010"), 66),

        # 2011 movements
        (fac_id, cat_emp, pid("payments 2011"), -24),
        (fac_id, cat_other, pid("payments 2011"), -36),
        (fac_id, cat_total, pid("payments 2011"), -60),

        (fac_id, cat_emp, pid("adjustments 2011"), 47),
        (fac_id, cat_other, pid("adjustments 2011"), -3),
        (fac_id, cat_total, pid("adjustments 2011"), 44),

        # Balance 31-Dec-2011
        (fac_id, cat_emp, pid("balance at december 31 2011"), 50),
        (fac_id, cat_other, pid("balance at december 31 2011"), 0),
        (fac_id, cat_total, pid("balance at december 31 2011"), 50),
    ]

    cur.executemany(
        """
        INSERT INTO amounts (facility_id, category_id, period_id, amount)
        VALUES (?,?,?,?);
        """,
        rows,
    )


# ---------------------------------------------------------------------------
# Insert NOISE data for non-Avondale facilities to increase complexity
# ---------------------------------------------------------------------------

def insert_noise_data(cur: sqlite3.Cursor):
    seed(42)  # deterministic noise

    # Get IDs
    cur.execute("SELECT id FROM facilities WHERE name != 'Avondale';")
    noise_facilities = [r[0] for r in cur.fetchall()]
    cur.execute("SELECT id FROM categories;")
    cat_ids = [r[0] for r in cur.fetchall()]
    cur.execute("SELECT id FROM periods;")
    period_ids = [r[0] for r in cur.fetchall()]

    bulk_rows = []
    for fac in noise_facilities:
        for pid_val in period_ids:
            # Sparse insert – roughly 1/6 chance
            if randint(0, 5):
                continue
            cat_id = choice(cat_ids)
            amt = randint(-120, 120)
            bulk_rows.append((fac, cat_id, pid_val, amt))
    cur.executemany(
        "INSERT INTO amounts (facility_id, category_id, period_id, amount) VALUES (?,?,?,?);",
        bulk_rows,
    )


# ---------------------------------------------------------------------------
# Top-level helper
# ---------------------------------------------------------------------------

def create_db(conn: sqlite3.Connection):
    cur = conn.cursor()
    create_schema(cur)
    insert_dimensions(cur)
    insert_avondale_real_data(cur)
    insert_noise_data(cur)
    conn.commit()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB (fixed)")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite DB file to create/overwrite",
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    conn.execute("PRAGMA foreign_keys = ON;")
    create_db(conn)
    conn.close()


if __name__ == "__main__":
    main()
