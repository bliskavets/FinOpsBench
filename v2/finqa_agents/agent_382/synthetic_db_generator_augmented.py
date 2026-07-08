import argparse
import sqlite3
from pathlib import Path
from random import randint, uniform, choice

"""
Synthetic DB Generator (augmented version) for the PayPros-focused finance
scenario.  The goal is to make the database significantly richer so that an
agent has to navigate through additional (potentially distracting) tables and
rows, while the core information necessary to answer the question is still
present and internally consistent.

Schema overview (compared with the minimal version):

1. jurisdictions
   - id INTEGER PK
   - name TEXT UNIQUE

2. acquisitions
   - id INTEGER PK
   - name TEXT UNIQUE
   - acquisition_date TEXT (ISO)
   - jurisdiction_id INTEGER FK -> jurisdictions(id)

3. company_segments        -- purely distracting noise
   - id INTEGER PK
   - segment_name TEXT UNIQUE

4. acquisitions_segments   -- M:N link (noise)
   - acquisition_id INTEGER FK -> acquisitions(id)
   - segment_id     INTEGER FK -> company_segments(id)

5. asset_categories
   - id INTEGER PK
   - name TEXT UNIQUE

6. currencies              -- for multi-currency amounts (noise)
   - id INTEGER PK
   - code TEXT UNIQUE (e.g. "USD", "BRL")
   - to_usd_rate REAL       -- FX rate to convert to USD (approx)

7. acquisition_asset_allocations  (NOTE:  *no* tax flag here anymore!)
   - id INTEGER PK
   - acquisition_id INTEGER FK -> acquisitions(id)
   - asset_category_id INTEGER FK -> asset_categories(id)
   - currency_id INTEGER FK -> currencies(id)
   - amount REAL NOT NULL        -- amount expressed in the given currency

8. tax_rules               -- jurisdiction-specific deductibility rules
   - id INTEGER PK
   - jurisdiction_id INTEGER FK -> jurisdictions(id)
   - asset_category_id INTEGER FK -> asset_categories(id)
   - deductible INTEGER CHECK(deductible IN (0,1))
   - notes TEXT

The original minimal flag `deductible_for_tax` has been removed from the
allocation table.  Instead, one needs to JOIN through tax_rules *and*
jurisdictions to know if a particular asset amount is tax-deductible.

"""


# ---------------------------------------------------------------------------
# DB creation helpers
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS jurisdictions(
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );

        CREATE TABLE IF NOT EXISTS acquisitions(
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE,
            acquisition_date TEXT,
            jurisdiction_id INTEGER,
            FOREIGN KEY(jurisdiction_id) REFERENCES jurisdictions(id)
        );

        CREATE TABLE IF NOT EXISTS company_segments(
            id INTEGER PRIMARY KEY,
            segment_name TEXT UNIQUE
        );

        CREATE TABLE IF NOT EXISTS acquisitions_segments(
            acquisition_id INTEGER,
            segment_id INTEGER,
            FOREIGN KEY(acquisition_id) REFERENCES acquisitions(id),
            FOREIGN KEY(segment_id) REFERENCES company_segments(id)
        );

        CREATE TABLE IF NOT EXISTS asset_categories(
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );

        CREATE TABLE IF NOT EXISTS currencies(
            id INTEGER PRIMARY KEY,
            code TEXT UNIQUE,
            to_usd_rate REAL
        );

        CREATE TABLE IF NOT EXISTS acquisition_asset_allocations(
            id INTEGER PRIMARY KEY,
            acquisition_id INTEGER,
            asset_category_id INTEGER,
            currency_id INTEGER,
            amount REAL NOT NULL,
            FOREIGN KEY(acquisition_id)   REFERENCES acquisitions(id),
            FOREIGN KEY(asset_category_id) REFERENCES asset_categories(id),
            FOREIGN KEY(currency_id)      REFERENCES currencies(id)
        );

        CREATE TABLE IF NOT EXISTS tax_rules(
            id INTEGER PRIMARY KEY,
            jurisdiction_id INTEGER,
            asset_category_id INTEGER,
            deductible INTEGER NOT NULL CHECK (deductible IN (0,1)),
            notes TEXT,
            FOREIGN KEY(jurisdiction_id)   REFERENCES jurisdictions(id),
            FOREIGN KEY(asset_category_id) REFERENCES asset_categories(id)
        );
        """
    )
    conn.commit()


# ---------------------------------------------------------------------------
# Data seeding helpers
# ---------------------------------------------------------------------------

def _get_id(cur: sqlite3.Cursor, table: str, key: str, value):
    cur.execute(f"SELECT id FROM {table} WHERE {key} = ?", (value,))
    row = cur.fetchone()
    if row:
        return row[0]
    raise RuntimeError(f"{table}.{key}={value} not found while seeding DB.")


def seed_reference_data(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Jurisdictions
    jurisdictions = ["USA", "Brazil", "Czech Republic", "Canada", "UK"]
    cur.executemany(
        "INSERT OR IGNORE INTO jurisdictions(name) VALUES (?);",
        [(j,) for j in jurisdictions],
    )

    # Company segments (mostly noise)
    segments = [
        "North America Merchant Services",
        "International Merchant Services",
        "Issuer Solutions",
        "Business & Consumer Solutions",
        "Corporate Overhead",
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO company_segments(segment_name) VALUES (?);",
        [(s,) for s in segments],
    )

    # Currencies
    currency_tuples = [
        ("USD", 1.0),
        ("BRL", 0.20),  # ~5 BRL per USD
        ("CZK", 0.045),  # ~22 CZK per USD
        ("CAD", 0.75),
        ("GBP", 1.25),
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO currencies(code, to_usd_rate) VALUES (?, ?);",
        currency_tuples,
    )

    # Asset categories
    categories = [
        "goodwill",
        "customer-related intangible assets",
        "contract-based intangible assets",
        "acquired technology",
        "fixed assets",
        "other assets",
        "brand name",
        "cash",
        "inventory",
    ]
    cur.executemany(
        "INSERT OR IGNORE INTO asset_categories(name) VALUES (?);",
        [(c,) for c in categories],
    )

    conn.commit()


# ---------------------------------------------------------------------------
# Seed real (PayPros) + distractor acquisitions & tax rules
# ---------------------------------------------------------------------------

def seed_acquisitions_and_allocations(conn: sqlite3.Connection):
    cur = conn.cursor()

    # Helper lambdas
    jid = lambda name: _get_id(cur, "jurisdictions", "name", name)
    cid = lambda code: _get_id(cur, "currencies", "code", code)
    catid = lambda name: _get_id(cur, "asset_categories", "name", name)

    # --- PAYPROS (the acquisition relevant to the question) ---
    cur.execute(
        "INSERT INTO acquisitions(name, acquisition_date, jurisdiction_id) VALUES (?,?,?);",
        ("PayPros", "2014-03-04", jid("USA")),
    )
    paypros_id = cur.lastrowid

    usd = cid("USD")
    paypros_assets = [
        (catid("goodwill"),                          271_577),
        (catid("customer-related intangible assets"),147_500),
        (catid("contract-based intangible assets"),   31_000),
        (catid("acquired technology"),                10_700),
        (catid("fixed assets"),                        1_680),
        (catid("other assets"),                        4_230),
    ]
    cur.executemany(
        "INSERT INTO acquisition_asset_allocations(acquisition_id, asset_category_id, currency_id, amount) VALUES (?,?,?,?);",
        [(paypros_id, cat, usd, amt) for cat, amt in paypros_assets],
    )

    # Add segment links (noise)
    north_america_seg_id = _get_id(cur, "company_segments", "segment_name", "North America Merchant Services")
    cur.execute(
        "INSERT INTO acquisitions_segments(acquisition_id, segment_id) VALUES (?,?);",
        (paypros_id, north_america_seg_id),
    )

    # --- DISTRACTOR acquisitions (random amounts & jurisdictions) ---
    fake_acqs = [
        ("Comercia Brazil JV", "2013-09-30", "Brazil"),
        ("AmEx Czech Portfolio", "2013-10-24", "Czech Republic"),
        ("Maple Payments", "2015-01-20", "Canada"),
        ("Albion Fintech", "2015-06-11", "UK"),
    ]

    for name, date, jname in fake_acqs:
        cur.execute(
            "INSERT INTO acquisitions(name, acquisition_date, jurisdiction_id) VALUES (?,?,?);",
            (name, date, jid(jname)),
        )
        acq_id = cur.lastrowid
        # Attach 1-3 random segments
        segment_ids = [randint(1, 5) for _ in range(randint(1, 3))]
        cur.executemany(
            "INSERT INTO acquisitions_segments(acquisition_id, segment_id) VALUES (?,?);",
            [(acq_id, sid) for sid in segment_ids],
        )
        # Insert 4-6 random asset allocations in various currencies
        all_cats = [catid(c) for c in [
            "goodwill",
            "customer-related intangible assets",
            "contract-based intangible assets",
            "acquired technology",
            "fixed assets",
            "other assets",
            "brand name",
            "cash",
            "inventory",
        ]]
        currency_ids = [cid("USD"), cid("BRL"), cid("CZK"), cid("CAD"), cid("GBP")]
        for _ in range(randint(4, 6)):
            cur.execute(
                "INSERT INTO acquisition_asset_allocations(acquisition_id, asset_category_id, currency_id, amount) VALUES (?,?,?,?);",
                (
                    acq_id,
                    choice(all_cats),
                    choice(currency_ids),
                    round(uniform(1_000, 50_000), 2),
                ),
            )

    conn.commit()


# ---------------------------------------------------------------------------
# Seed jurisdiction-specific tax rules (critical to compute deductibility)
# ---------------------------------------------------------------------------

def seed_tax_rules(conn: sqlite3.Connection):
    cur = conn.cursor()
    jid = lambda name: _get_id(cur, "jurisdictions", "name", name)
    catid = lambda name: _get_id(cur, "asset_categories", "name", name)

    usa_rules = [
        ("goodwill", 0, "Goodwill is not deductible for tax purposes in the US."),
        ("customer-related intangible assets", 1, "Amortizable over 15 years (IRC 197)."),
        ("contract-based intangible assets", 1, "Amortizable over 15 years (IRC 197)."),
        ("acquired technology", 1, "Generally amortizable (IRC 197)."),
        ("fixed assets", 0, "Depreciable but not considered deductible in this context."),
        ("other assets", 0, "Miscellaneous, non-deductible."),
    ]
    for cat_name, flag, note in usa_rules:
        cur.execute(
            "INSERT INTO tax_rules(jurisdiction_id, asset_category_id, deductible, notes) VALUES (?,?,?,?);",
            (jid("USA"), catid(cat_name), flag, note),
        )

    # Simplified blanket rules for other jurisdictions (noise)
    for jname in ["Brazil", "Czech Republic", "Canada", "UK"]:
        for cat_name in [
            "goodwill",
            "customer-related intangible assets",
            "contract-based intangible assets",
            "acquired technology",
            "fixed assets",
            "other assets",
            "brand name",
            "cash",
            "inventory",
        ]:
            cur.execute(
                "INSERT INTO tax_rules(jurisdiction_id, asset_category_id, deductible, notes) VALUES (?,?,?,?);",
                (
                    jid(jname),
                    catid(cat_name),
                    randint(0, 1),  # random true/false to confuse
                    f"Synthetic rule for {jname} – may or may not be deductible.",
                ),
            )

    conn.commit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite finance DB with richer schema and data.",
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite DB will be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    db_path = Path(args.output)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)

    try:
        create_schema(conn)
        seed_reference_data(conn)
        seed_acquisitions_and_allocations(conn)
        seed_tax_rules(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
