import argparse
import os
import sqlite3
import random


def create_augmented_finance_db(db_path: str):
    """Create a richer sqlite database that still contains the data needed to
    answer the question but with extra structure & noise to make reasoning
    harder for an LLM agent.
    
    Schema (high-level):
        items                – master list of balance-sheet items.
        reporting_units       – which legal / managerial entity reported the data.
        amounts               – numeric facts (item × unit × year).
        item_aliases          – alternative spellings / labels for an item.
    """

    # Ensure directory exists
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------- Schema definition ---------- #
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS items (
            item_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name   TEXT NOT NULL UNIQUE,
            statement   TEXT                 -- e.g. Balance Sheet / Income Statement
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reporting_units (
            unit_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            unit_name   TEXT NOT NULL UNIQUE,
            region      TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS amounts (
            amount_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id         INTEGER NOT NULL,
            unit_id         INTEGER NOT NULL,
            fiscal_year     INTEGER NOT NULL,
            amount_millions INTEGER NOT NULL,
            currency        TEXT DEFAULT 'USD',
            audited         INTEGER DEFAULT 1,        -- 1 = audited, 0 = unaudited
            FOREIGN KEY (item_id) REFERENCES items(item_id),
            FOREIGN KEY (unit_id) REFERENCES reporting_units(unit_id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS item_aliases (
            alias        TEXT PRIMARY KEY,
            item_id      INTEGER NOT NULL,
            FOREIGN KEY (item_id) REFERENCES items(item_id)
        );
        """
    )

    # ---------- Populate dimension tables ---------- #
    # Items we care about + decoys
    items = [
        ("Carrying Amount Reported on the Consolidated Balance Sheet", "Balance Sheet"),
        ("Total Assets", "Balance Sheet"),
        ("Total Liabilities", "Balance Sheet"),
        ("Net Interest Income", "Income Statement"),
        ("Provision for Credit Losses", "Income Statement"),
    ]
    cur.executemany("INSERT OR IGNORE INTO items (item_name, statement) VALUES (?, ?);", items)

    # Reporting units (only consolidated numbers are useful for the task)
    units = [
        ("Citigroup – Consolidated", "Global"),
        ("Citigroup – North America", "NA"),
        ("Citigroup – EMEA", "EMEA"),
        ("Citigroup – APAC", "APAC"),
    ]
    cur.executemany("INSERT OR IGNORE INTO reporting_units (unit_name, region) VALUES (?, ?);", units)

    # Build a small helper map (name → id) to ease inserts
    cur.execute("SELECT item_id, item_name FROM items;")
    item_id_by_name = {name: iid for iid, name in cur.fetchall()}

    cur.execute("SELECT unit_id, unit_name FROM reporting_units;")
    unit_id_by_name = {name: uid for uid, name in cur.fetchall()}

    # ---------- Populate fact table ---------- #
    # 1. Insert required facts for the task (carrying amount 2007 & 2008 for consolidated unit)
    required_rows = [
        (item_id_by_name["Carrying Amount Reported on the Consolidated Balance Sheet"],
         unit_id_by_name["Citigroup – Consolidated"], 2007, 6392, "USD", 1),
        (item_id_by_name["Carrying Amount Reported on the Consolidated Balance Sheet"],
         unit_id_by_name["Citigroup – Consolidated"], 2008, 4273, "USD", 1),
    ]

    cur.executemany(
        """
        INSERT INTO amounts (item_id, unit_id, fiscal_year, amount_millions, currency, audited)
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        required_rows,
    )

    # 2. Insert a bunch of decoy facts for other items / units / years
    random.seed(42)
    decoy_years = [2006, 2007, 2008, 2009]
    for item_name in ["Total Assets", "Total Liabilities", "Net Interest Income", "Provision for Credit Losses"]:
        for unit_name in unit_id_by_name:
            for yr in decoy_years:
                # Skip if this exact combo already exists (unlikely but safe)
                item_id = item_id_by_name[item_name]
                unit_id = unit_id_by_name[unit_name]
                if unit_name == "Citigroup – Consolidated" and yr in [2007, 2008]:
                    # we only inserted carrying amount; allow decoys for other items
                    pass
                amt = random.randint(500, 20000)
                cur.execute(
                    """
                    INSERT INTO amounts (item_id, unit_id, fiscal_year, amount_millions, currency, audited)
                    VALUES (?, ?, ?, ?, 'USD', 1);
                    """,
                    (item_id, unit_id, yr, amt),
                )

    # ---------- Populate aliases table ---------- #
    aliases = [
        ("Carrying Amount (Consolidated)", item_id_by_name["Carrying Amount Reported on the Consolidated Balance Sheet"]),
        ("Consolidated Carrying Amount", item_id_by_name["Carrying Amount Reported on the Consolidated Balance Sheet"]),
        ("Total Assets", item_id_by_name["Total Assets"]),
    ]
    cur.executemany("INSERT OR IGNORE INTO item_aliases (alias, item_id) VALUES (?, ?);", aliases)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic finance sqlite database with extra complexity.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path of the generated sqlite database.",
    )
    args = parser.parse_args()

    create_augmented_finance_db(args.output)


if __name__ == "__main__":
    main()
