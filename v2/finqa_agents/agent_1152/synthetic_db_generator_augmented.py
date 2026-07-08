import argparse
import sqlite3
import os

"""
synthetic_db_generator_augmented.py
----------------------------------
This script builds a *richer* SQLite database than the minimal version
created earlier.  The goal is to increase the indirection required to
recover the numbers that ultimately allow an agent (or our deterministic
solver) to answer the question:

    "What was the total occupancy and facility costs together with
    depreciation expense in 2007, in millions of dollars?"

Design choices to add complexity
================================
1. **Normalised schema** – the information needed to compute the answer
   is split across four tables that must be joined or queried in two
   hops:
       • `expense_change_dollar` holds the *dollar* change vs. prior year.
       • `expense_change_percent` holds the *percent* change and is keyed
         by a *foreign key* into the previous table (1-to-1 mapping).
   This separation forces an agent to call at least two tools (or to
   perform one SQL JOIN under the hood) to obtain both numbers.

2. **Additional noise** – The DB contains many extra categories, fiscal
   years, and data points that are *irrelevant* to the answer but could
   mislead a poorly-designed agent.  Only one specific category/year
   combination («OFD», 2008) contains the pair (18 mn, 12 %) needed to
   back-solve the 2007 figure (150 mn).

3. **Descriptive yet cryptic codes** – Categories are referenced by a
   short code (e.g., «OFD»).  A separate table maps the code to a human
   description.  The tools we will expose later purposely work with the
   code, meaning an agent must know/decide that «OFD» → occupancy &
   facility & depreciation.

Schema overview
===============
• expense_categories(id INTEGER PK, code TEXT UNIQUE, description TEXT)
• yearly_expense_amounts(id INTEGER PK, category_id INT FK, fiscal_year INT, amount_mn REAL)
• expense_change_dollar(id INTEGER PK, category_id INT FK, fiscal_year INT, change_mn REAL)
• expense_change_percent(change_id INT PK FK -> expense_change_dollar.id, change_pct REAL)

Only the «OFD» row for 2008 is ultimately useful, but plenty of other
rows are inserted for obfuscation.
"""


def create_augmented_database(db_path: str):
    # Ensure directory exists
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ----- Drop old tables if any (idempotency) -----
    cur.executescript(
        """
        DROP TABLE IF EXISTS expense_change_percent;
        DROP TABLE IF EXISTS expense_change_dollar;
        DROP TABLE IF EXISTS yearly_expense_amounts;
        DROP TABLE IF EXISTS expense_categories;
        """
    )

    # ----- Create tables -----
    cur.executescript(
        """
        CREATE TABLE expense_categories (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            code         TEXT UNIQUE NOT NULL,
            description  TEXT NOT NULL
        );

        CREATE TABLE yearly_expense_amounts (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,
            amount_mn    REAL     NOT NULL,
            UNIQUE(category_id, fiscal_year),
            FOREIGN KEY(category_id) REFERENCES expense_categories(id)
        );

        CREATE TABLE expense_change_dollar (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id  INTEGER NOT NULL,
            fiscal_year  INTEGER NOT NULL,   -- the *current* year of the movement (vs prior)
            change_mn    REAL NOT NULL,
            UNIQUE(category_id, fiscal_year),
            FOREIGN KEY(category_id) REFERENCES expense_categories(id)
        );

        CREATE TABLE expense_change_percent (
            change_id    INTEGER PRIMARY KEY, -- 1-to-1 with expense_change_dollar.id
            change_pct   REAL NOT NULL,
            FOREIGN KEY(change_id) REFERENCES expense_change_dollar(id)
        );
        """
    )

    # ----- Insert category master data -----
    categories = [
        ("COMP", "Compensation and related costs"),
        ("ADMIN", "Administrative fees"),
        ("OFD", "Occupancy and facility costs with depreciation"),
        ("OTH", "Other operating expenses"),
    ]
    cur.executemany("INSERT INTO expense_categories(code, description) VALUES(?, ?);", categories)

    # Helper to get category_id from code
    def cat_id(code: str) -> int:
        cur.execute("SELECT id FROM expense_categories WHERE code = ?;", (code,))
        (cid,) = cur.fetchone()
        return cid

    # ----- Insert yearly amounts (noise + useful) -----
    yearly_rows = [
        # Some irrelevant numbers for 2007 & 2008 for other categories
        (cat_id("COMP"), 2007, 800.0),
        (cat_id("COMP"), 2008, 818.4),
        (cat_id("ADMIN"), 2007, 348.1),
        (cat_id("ADMIN"), 2008, 353.9),
        # Our target category: we store ONLY 2008 to force back-calculation for 2007
        (cat_id("OFD"), 2008, 168.0),
        # Irrelevant extra years
        (cat_id("OFD"), 2009, 170.5),
        (cat_id("OTH"), 2008, 120.0),
    ]
    cur.executemany(
        "INSERT INTO yearly_expense_amounts(category_id, fiscal_year, amount_mn) VALUES(?, ?, ?);",
        yearly_rows,
    )

    # ----- Insert expense change – dollar amounts -----
    change_rows = [
        # Compensation costs 2008 vs 2007 (+18.4)
        (cat_id("COMP"), 2008, 18.4),
        # Administrative fees 2008 vs 2007 (+5.8)
        (cat_id("ADMIN"), 2008, 5.8),
        # OUR TARGET: Occupancy & facility & depreciation 2008 vs 2007 (+18)
        (cat_id("OFD"), 2008, 18.0),
        # Other category noise
        (cat_id("OTH"), 2008, 3.3),
    ]
    cur.executemany(
        "INSERT INTO expense_change_dollar(category_id, fiscal_year, change_mn) VALUES(?, ?, ?);",
        change_rows,
    )

    # Retrieve ids just inserted to link percent rows
    cur.execute("SELECT id, category_id, fiscal_year FROM expense_change_dollar;")
    dollar_rows = cur.fetchall()
    percent_rows = []
    for change_id, category_id, fiscal_year in dollar_rows:
        # Map to the corresponding percent change.  Only some are *true*; others are arbitrary noise.
        if category_id == cat_id("COMP") and fiscal_year == 2008:
            pct = 2.3
        elif category_id == cat_id("ADMIN") and fiscal_year == 2008:
            pct = 1.67  # 5.8 / 348.1 ≈ 1.67%
        elif category_id == cat_id("OFD") and fiscal_year == 2008:
            pct = 12.0  # THE critical number!
        elif category_id == cat_id("OTH"):
            pct = 2.8
        else:
            pct = 0.0  # Fallback (should not occur)
        percent_rows.append((change_id, pct))

    cur.executemany("INSERT INTO expense_change_percent(change_id, change_pct) VALUES(?, ?);", percent_rows)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite database will be created.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
