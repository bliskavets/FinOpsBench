import argparse
import sqlite3
from pathlib import Path
import random
from datetime import date

# ---------------------------------------------------------------------------
# AUGMENTED SYNTHETIC DB GENERATOR
# ---------------------------------------------------------------------------
# The purpose of this generator is to create a *richer* synthetic finance
# database than the minimal one that was sufficient to answer the question.
# We introduce a small data-model that mimics a reporting data-warehouse:
#   • companies                – master list of reporting entities
#   • fiscal_years             – the fiscal periods (one row per company/year)
#   • categories               – high-level buckets such as “tax related”
#   • line_items               – individual disclosure line items, linked to a
#                                 category (and optionally parent line item)
#   • reported_amounts         – fact table with the numeric amounts
#   • currencies               – code + FX rate to USD (to add irrelevant noise)
#
# Only a *subset* of the rows is required to answer our target question; the
# rest exists to make the environment more realistic and to create potential
# distractions for an agent.
# ---------------------------------------------------------------------------


def create_schema(cur: sqlite3.Cursor):
    cur.executescript(
        """
        DROP TABLE IF EXISTS reported_amounts;
        DROP TABLE IF EXISTS line_items;
        DROP TABLE IF EXISTS categories;
        DROP TABLE IF EXISTS fiscal_years;
        DROP TABLE IF EXISTS companies;
        DROP TABLE IF EXISTS currencies;

        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE fiscal_years (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            report_date DATE NOT NULL,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );

        CREATE TABLE categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE line_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            parent_id INTEGER,
            FOREIGN KEY (category_id) REFERENCES categories(id),
            FOREIGN KEY (parent_id) REFERENCES line_items(id)
        );

        CREATE TABLE currencies (
            code TEXT PRIMARY KEY,
            usd_rate REAL NOT NULL  -- 1 unit of currency to USD
        );

        CREATE TABLE reported_amounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fiscal_year_id INTEGER NOT NULL,
            line_item_id INTEGER NOT NULL,
            currency_code TEXT NOT NULL,
            amount REAL NOT NULL,          -- stored in original currency units
            amount_thousands_usd INTEGER NOT NULL, -- cached conversion for speed
            FOREIGN KEY (fiscal_year_id) REFERENCES fiscal_years(id),
            FOREIGN KEY (line_item_id) REFERENCES line_items(id),
            FOREIGN KEY (currency_code) REFERENCES currencies(code)
        );
        """
    )


def seed_reference_data(cur: sqlite3.Cursor):
    # Companies
    cur.execute("INSERT INTO companies (name) VALUES (?)", ("American Tower Corporation",))
    atc_id = cur.lastrowid

    # Add a couple of irrelevant companies
    for comp in ["FooTel Communications", "BarNet Infrastructure"]:
        cur.execute("INSERT INTO companies (name) VALUES (?)", (comp,))

    # Fiscal years (only 2011-2013 for ATC; random years for others)
    fy_map = {}  # (company_id, year) -> fiscal_year_id
    for yr in (2011, 2012, 2013):
        cur.execute(
            "INSERT INTO fiscal_years (company_id, year, report_date) VALUES (?, ?, ?)",
            (atc_id, yr, date(yr, 12, 31).isoformat()),
        )
        fy_map[(atc_id, yr)] = cur.lastrowid

    # Other companies with noisy fiscal years
    cur.execute("SELECT id FROM companies WHERE name != ?", ("American Tower Corporation",))
    other_company_ids = [row[0] for row in cur.fetchall()]
    for cid in other_company_ids:
        for yr in random.sample(range(2008, 2015), 5):
            cur.execute(
                "INSERT INTO fiscal_years (company_id, year, report_date) VALUES (?, ?, ?)",
                (cid, yr, date(yr, 12, 31).isoformat()),
            )

    # Categories
    categories = [
        "Tax Related Assets",
        "Prepaid Expenses",
        "Current Assets Misc.",
        "Liabilities",
        "Equity",
    ]
    cat_ids = {}
    for cat in categories:
        cur.execute("INSERT INTO categories (name) VALUES (?)", (cat,))
        cat_ids[cat] = cur.lastrowid

    # Line items (relevant ones + decoys)
    line_items = [
        ("Prepaid Income Tax", "Tax Related Assets"),
        ("VAT and Other Consumption Tax Receivables", "Tax Related Assets"),
        ("Prepaid Operating Ground Leases", "Prepaid Expenses"),
        ("Prepaid Assets", "Prepaid Expenses"),
        ("Other Miscellaneous Current Assets", "Current Assets Misc."),
        ("Total Prepaid & Other Current Assets", "Current Assets Misc."),  # denominator
        # decoys
        ("Accounts Receivable", "Current Assets Misc."),
        ("Inventory", "Current Assets Misc."),
        ("Deferred Tax Liability", "Liabilities"),
        ("Common Stock", "Equity"),
    ]
    line_item_ids = {}
    for name, cat in line_items:
        cur.execute(
            "INSERT INTO line_items (category_id, name) VALUES (?, ?)",
            (cat_ids[cat], name),
        )
        line_item_ids[name] = cur.lastrowid

    # Currencies – only two to add some complexity
    cur.executemany(
        "INSERT INTO currencies (code, usd_rate) VALUES (?, ?)",
        [
            ("USD", 1.0),
            ("EUR", 1.1),  # pretend 1 EUR = 1.1 USD
        ],
    )

    # Helper to insert a number (original in USD for simplicity)
    def insert_amount(fy_id: int, li_name: str, amount_thousands_usd: int):
        cur.execute(
            """
            INSERT INTO reported_amounts (
                fiscal_year_id, line_item_id, currency_code, amount, amount_thousands_usd
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                fy_id,
                line_item_ids[li_name],
                "USD",
                amount_thousands_usd * 1000,  # store full USD value (not thousands) just for noise
                amount_thousands_usd,
            ),
        )

    # ------- Insert the truly relevant ATC numbers (in thousands USD) ---------
    atc_2012_fy_id = fy_map[(atc_id, 2012)]
    insert_amount(atc_2012_fy_id, "Prepaid Income Tax", 57_665)
    insert_amount(atc_2012_fy_id, "VAT and Other Consumption Tax Receivables", 22_443)
    insert_amount(atc_2012_fy_id, "Prepaid Operating Ground Leases", 56_916)
    insert_amount(atc_2012_fy_id, "Prepaid Assets", 19_037)
    insert_amount(atc_2012_fy_id, "Other Miscellaneous Current Assets", 66_790)
    insert_amount(atc_2012_fy_id, "Total Prepaid & Other Current Assets", 222_851)

    # Add 2011 and 2013 ATC data (realistic or slightly perturbed)
    atc_2011_fy_id = fy_map[(atc_id, 2011)]
    insert_amount(atc_2011_fy_id, "Prepaid Income Tax", 31_384)
    insert_amount(atc_2011_fy_id, "VAT and Other Consumption Tax Receivables", 81_276)
    insert_amount(atc_2011_fy_id, "Total Prepaid & Other Current Assets", 250_273)

    atc_2013_fy_id = fy_map[(atc_id, 2013)]
    # Use random-ish numbers just to fill space
    insert_amount(atc_2013_fy_id, "Prepaid Income Tax", 60_000)
    insert_amount(atc_2013_fy_id, "Total Prepaid & Other Current Assets", 230_000)

    # Insert irrelevant data for other companies in various currencies
    cur.execute("SELECT id FROM fiscal_years WHERE company_id != ?", (atc_id,))
    irrelevant_fy_ids = [row[0] for row in cur.fetchall()]
    decoy_line_item_ids = [lid for name, lid in line_item_ids.items() if "Total" not in name]

    for fy_id in irrelevant_fy_ids:
        for lid in random.sample(decoy_line_item_ids, k=3):
            # Amount in original EUR – then convert to thousands USD using rate 1.1
            amount_eur_thousands = random.randint(10_000, 100_000)
            amount_thousands_usd = int(amount_eur_thousands * 1.1)
            cur.execute(
                """
                INSERT INTO reported_amounts (
                    fiscal_year_id, line_item_id, currency_code, amount, amount_thousands_usd
                ) VALUES (?, ?, 'EUR', ?, ?)
                """,
                (
                    fy_id,
                    lid,
                    amount_eur_thousands * 1000,
                    amount_thousands_usd,
                ),
            )


def create_augmented_db(db_path: Path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    seed_reference_data(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic SQLite finance DB that is intentionally noisy and relational."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path to the SQLite database to be created/overwritten.",
    )
    args = parser.parse_args()

    db_file = Path(args.output).resolve()
    create_augmented_db(db_file)
