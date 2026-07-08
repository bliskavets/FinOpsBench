import argparse
import os
import sqlite3
import random
from datetime import date, timedelta

"""
synthetic_db_generator_augmented.py
----------------------------------
Creates a *richer* synthetic finance SQLite database that encodes the facts
required to answer the question but also adds a significant amount of
additional structure and noise so that agentic models must perform multi-hop
reasoning and avoid distractors.

Schema (augmented version)
==========================
1. companies
   - id                INTEGER  PK
   - legal_name        TEXT     UNIQUE
   - ticker            TEXT
   - country           TEXT

2. currency_rates   (FX rates versus USD on specific dates)
   - id                INTEGER  PK
   - fx_date           TEXT     YYYY-MM-DD
   - currency          TEXT     e.g. "EUR"
   - usd_rate          REAL     # how many USD for 1 unit of currency on that date

3. acquisitions
   - id                INTEGER  PK
   - acquirer_id       INTEGER  FK -> companies(id)
   - target_id         INTEGER  FK -> companies(id)
   - announce_date     TEXT
   - close_date        TEXT
   - total_purchase_price_local REAL   # expressed in *local* currency of the transaction
   - currency          TEXT            # ISO currency code of the purchase price

4. purchase_price_categories
   - id                INTEGER  PK
   - name              TEXT     UNIQUE

5. purchase_price_items
   - id                INTEGER  PK
   - acquisition_id    INTEGER  FK -> acquisitions(id)
   - category_id       INTEGER  FK -> purchase_price_categories(id)
   - item_name         TEXT
   - amount_local      REAL     # value in the same local currency as acquisitions.currency

Rationale for added complexity
==============================
*  FX layer means an agent *could* be distracted into converting currencies
   although, for the Eastern Echo deal, the currency is already USD (rate 1).
*  Splitting items into a category table forces an extra join/hop.
*  We insert multiple unrelated companies/acquisitions with partially overlapping
   item names so that naive look-ups may grab wrong rows if they forget to
   filter by acquisition.
"""

# ---------------------------------------------------------------------------
# Helper functions for fake data
# ---------------------------------------------------------------------------

def make_company(cur, name: str, ticker: str, country: str) -> int:
    cur.execute(
        """
        INSERT INTO companies (legal_name, ticker, country) VALUES (?, ?, ?)
        """,
        (name, ticker, country),
    )
    return cur.lastrowid


def random_date(start_year: int = 2000, end_year: int = 2020):
    start = date(start_year, 1, 1)
    end = date(end_year, 12, 31)
    delta = (end - start).days
    return (start + timedelta(days=random.randint(0, delta))).isoformat()


# ---------------------------------------------------------------------------
# Core DB generation logic
# ---------------------------------------------------------------------------

def generate_db(path: str):
    if os.path.exists(path):
        os.remove(path)

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    # Enable FK constraints
    cur.execute("PRAGMA foreign_keys = ON;")

    # ------------------------------------------------------------------
    #  Create tables
    # ------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE companies (
            id          INTEGER PRIMARY KEY,
            legal_name  TEXT UNIQUE,
            ticker      TEXT,
            country     TEXT
        );

        CREATE TABLE currency_rates (
            id          INTEGER PRIMARY KEY,
            fx_date     TEXT,
            currency    TEXT,
            usd_rate    REAL
        );

        CREATE TABLE acquisitions (
            id                           INTEGER PRIMARY KEY,
            acquirer_id                  INTEGER,
            target_id                    INTEGER,
            announce_date                TEXT,
            close_date                   TEXT,
            total_purchase_price_local   REAL,
            currency                     TEXT,
            FOREIGN KEY(acquirer_id) REFERENCES companies(id),
            FOREIGN KEY(target_id)   REFERENCES companies(id)
        );

        CREATE TABLE purchase_price_categories (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE
        );

        CREATE TABLE purchase_price_items (
            id              INTEGER PRIMARY KEY,
            acquisition_id  INTEGER,
            category_id     INTEGER,
            item_name       TEXT,
            amount_local    REAL,
            FOREIGN KEY(acquisition_id)  REFERENCES acquisitions(id),
            FOREIGN KEY(category_id)     REFERENCES purchase_price_categories(id)
        );
        """
    )

    # ------------------------------------------------------------------
    #  Seed reference data – FX rates (a few sample days & currencies)
    # ------------------------------------------------------------------
    fx_rows = [
        ("2007-12-10", "USD", 1.0),
        ("2007-12-10", "EUR", 1.47),
        ("2007-12-10", "GBP", 2.03),
        ("2009-05-14", "USD", 1.0),
        ("2009-05-14", "EUR", 1.36),
        ("2009-05-14", "JPY", 0.0102),
    ]
    cur.executemany(
        "INSERT INTO currency_rates (fx_date, currency, usd_rate) VALUES (?, ?, ?);",
        fx_rows,
    )

    # ------------------------------------------------------------------
    #  Seed companies (Eastern Echo, Schlumberger + some distractors)
    # ------------------------------------------------------------------
    schlumberger_id = make_company(cur, "Schlumberger Limited", "SLB", "USA")
    eastern_echo_id = make_company(cur, "Eastern Echo Holding PLC", "—", "UAE")

    # Distractor companies
    dummy_cos = [
        ("Beta Exploration Inc", "BETA", "CAN"),
        ("Gamma Marine Services", "GMS", "NOR"),
        ("Delta Energy Solutions", "DEL", "USA"),
        ("Zeta Offshore Drilling", "ZOD", "UK"),
    ]
    for n, t, c in dummy_cos:
        make_company(cur, n, t, c)

    # ------------------------------------------------------------------
    #  Insert purchase-price allocation categories
    # ------------------------------------------------------------------
    categories = ["current assets", "non-current assets", "liabilities"]
    category_ids = {}
    for cat in categories:
        cur.execute(
            "INSERT INTO purchase_price_categories (name) VALUES (?);", (cat,)
        )
        category_ids[cat] = cur.lastrowid

    # ------------------------------------------------------------------
    #  Insert *target* acquisition (Eastern Echo)
    # ------------------------------------------------------------------
    cur.execute(
        """
        INSERT INTO acquisitions (
            acquirer_id, target_id, announce_date, close_date, total_purchase_price_local, currency
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        (
            schlumberger_id,
            eastern_echo_id,
            "2007-09-22",
            "2007-12-10",
            838.0,  # already in USD
            "USD",
        ),
    )
    eastern_echo_acq_id = cur.lastrowid

    # Allocation lines for Eastern Echo (values in USD millions)
    ee_items = [
        ("cash and short-term investments", 266.0, "current assets"),
        ("other current assets", 23.0, "current assets"),
        ("fixed income investments held to maturity", 54.0, "current assets"),
        ("vessels under construction", 694.0, "non-current assets"),
        ("accounts payable and accrued liabilities", -17.0, "liabilities"),
        ("long-term debt", -182.0, "liabilities"),
    ]
    for item_name, amount, cat in ee_items:
        cur.execute(
            """
            INSERT INTO purchase_price_items (acquisition_id, category_id, item_name, amount_local)
            VALUES (?, ?, ?, ?);
            """,
            (eastern_echo_acq_id, category_ids[cat], item_name, amount),
        )

    # ------------------------------------------------------------------
    #  Insert several *distractor* acquisitions in other currencies
    # ------------------------------------------------------------------
    company_ids = [row[0] for row in cur.execute("SELECT id FROM companies WHERE id NOT IN (?, ?);", (schlumberger_id, eastern_echo_id))]

    for _ in range(4):
        acquirer_id = random.choice(company_ids)
        target_id = random.choice(company_ids)
        while target_id == acquirer_id:
            target_id = random.choice(company_ids)

        currency = random.choice(["EUR", "GBP", "JPY"])
        total_local = round(random.uniform(200, 1500), 2)
        cur.execute(
            """
            INSERT INTO acquisitions (acquirer_id, target_id, announce_date, close_date, total_purchase_price_local, currency)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (
                acquirer_id,
                target_id,
                random_date(),
                random_date(),
                total_local,
                currency,
            ),
        )
        acq_id = cur.lastrowid

        # Add 3-5 random allocation items per fake deal
        n_items = random.randint(3, 5)
        fake_item_names = [
            "goodwill",
            "intangibles",
            "equipment",
            "software licenses",
            "deferred tax liability",
            "inventory",
        ]
        for _ in range(n_items):
            item_name = random.choice(fake_item_names)
            amount = round(random.uniform(-100, 600), 2)
            cat_key = "non-current assets" if amount > 0 else "liabilities"
            cur.execute(
                """
                INSERT INTO purchase_price_items (acquisition_id, category_id, item_name, amount_local)
                VALUES (?, ?, ?, ?);
                """,
                (acq_id, category_ids[cat_key], item_name, amount),
            )

    # ------------------------------------------------------------------
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB with acquisitions & price allocations."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the sqlite DB file (default: synthetic_finance.db)",
    )
    args = parser.parse_args()
    generate_db(args.output)


if __name__ == "__main__":
    main()
