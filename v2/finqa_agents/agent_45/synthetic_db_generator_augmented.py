import argparse
import sqlite3
from pathlib import Path

"""
This script builds an AUGMENTED version of the synthetic finance database used
in the earlier steps.  The goal of the augmentation is to introduce more
real-world complexity and potential “traps” for an autonomous agent, while
keeping the ground-truth answer (goodwill percentage for the 2007-01-29 ICOS
acquisition) reachable – but in more hops.

Main augmentations:
1.  A richer schema: assets are split into categories that must be joined to
    obtain the goodwill amount; liabilities are in a separate table that is
    not needed for this particular task but adds noise.
2.  Multiple acquisitions on the SAME date (2007-01-29).  Only one of them is
    ICOS; the others are decoys with different goodwill / purchase prices.
3.  Additional, irrelevant tables (fx_rates, persons) to enlarge the search
    space.

Tables created
--------------
acquisitions
    id                   INTEGER PK
    company_name         TEXT
    acquisition_date     TEXT  (ISO yyyy-mm-dd)
    total_purchase_price REAL   (USD millions)

asset_categories
    id                   INTEGER PK
    category_name        TEXT UNIQUE (e.g. “Goodwill”)

acquisition_assets
    id                   INTEGER PK
    acquisition_id       FK acquisitions.id
    category_id          FK asset_categories.id
    asset_name           TEXT
    amount               REAL  (USD millions; positive for assets)

acquisition_liabilities
    id, acquisition_id, liability_name, amount  (negative values)

fx_rates, persons        – totally irrelevant for the answer (noise).
"""

def create_db(db_path: Path):
    # Ensure clean build
    if db_path.exists():
        db_path.unlink()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Core tables
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id                   INTEGER PRIMARY KEY,
            company_name         TEXT NOT NULL,
            acquisition_date     TEXT NOT NULL,
            total_purchase_price REAL NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE asset_categories (
            id            INTEGER PRIMARY KEY,
            category_name TEXT NOT NULL UNIQUE
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE acquisition_assets (
            id             INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            category_id    INTEGER NOT NULL,
            asset_name     TEXT NOT NULL,
            amount         REAL NOT NULL,
            FOREIGN KEY(acquisition_id) REFERENCES acquisitions(id),
            FOREIGN KEY(category_id)    REFERENCES asset_categories(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE acquisition_liabilities (
            id             INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            liability_name TEXT NOT NULL,
            amount         REAL NOT NULL,
            FOREIGN KEY(acquisition_id) REFERENCES acquisitions(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # Noise / decoy tables (never used in the true solution)
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE fx_rates (
            date TEXT,
            currency TEXT,
            rate REAL,
            PRIMARY KEY(date, currency)
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE persons (
            id INTEGER PRIMARY KEY,
            full_name TEXT,
            role TEXT
        );
        """
    )

    # ------------------------------------------------------------------
    # Populate static dimension table – asset categories
    # ------------------------------------------------------------------
    categories = [
        "Goodwill",
        "Cash and Short-Term Investments",
        "Developed Product Technology",
        "Tax Benefit of Net Operating Losses",
        "Other Intangible Assets",
        "Tangible Assets",
        "Acquired In-Process Research and Development",
    ]
    cur.executemany(
        "INSERT INTO asset_categories (category_name) VALUES (?);",
        [(c,) for c in categories],
    )

    # Helper: lookup category id
    cur.execute("SELECT id, category_name FROM asset_categories;")
    cat_id = {name: cid for cid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # Populate acquisitions (add decoys and noise)
    # ------------------------------------------------------------------
    acquisitions_data = [
        # The real one of interest
        (1, "ICOS", "2007-01-29", 2320.7),
        # Same date – decoy 1
        (2, "PharmaX", "2007-01-29", 1500.0),
        # Same date – decoy 2 (small transaction)
        (3, "MicroBio", "2007-01-29", 85.4),
        # Other dates – historical noise
        (4, "Hypnion", "2007-04-30", 445.0),
        (5, "Ivy Animal Health", "2007-04-30", 150.7),
        (6, "TransPharma Deal", "2008-06-15", 120.3),
    ]
    cur.executemany(
        "INSERT INTO acquisitions (id, company_name, acquisition_date, total_purchase_price) VALUES (?, ?, ?, ?);",
        acquisitions_data,
    )

    # ------------------------------------------------------------------
    # Populate assets (both true and decoys)
    # ------------------------------------------------------------------
    asset_rows = []

    # ICOS assets – reflect values from the narrative
    asset_rows.extend(
        [
            (1, cat_id["Cash and Short-Term Investments"], "cash and equivalents", 197.7),
            (1, cat_id["Developed Product Technology"], "Cialis developed technology", 1659.9),
            (1, cat_id["Tax Benefit of Net Operating Losses"], "tax NOL benefit", 404.1),
            (1, cat_id["Goodwill"], "goodwill", 646.7),
            (1, cat_id["Acquired In-Process Research and Development"], "ipr&d", 303.5),
            (1, cat_id["Other Intangible Assets"], "misc intangible", -32.1),  # negative example
        ]
    )

    # PharmaX assets (decoy)
    asset_rows.extend(
        [
            (2, cat_id["Goodwill"], "goodwill", 200.0),
            (2, cat_id["Developed Product Technology"], "biologic platform", 900.0),
            (2, cat_id["Cash and Short-Term Investments"], "cash", 50.0),
        ]
    )

    # MicroBio assets (decoy tiny deal)
    asset_rows.extend(
        [
            (3, cat_id["Goodwill"], "goodwill", 10.0),
            (3, cat_id["Tangible Assets"], "lab equipment", 30.0),
        ]
    )

    # Hypnion (noise – different date)
    asset_rows.extend(
        [
            (4, cat_id["Acquired In-Process Research and Development"], "HY10275", 291.1),
            (4, cat_id["Goodwill"], "goodwill", 0.0),
        ]
    )

    # Ivy Animal Health (noise)
    asset_rows.extend(
        [
            (5, cat_id["Goodwill"], "goodwill", 25.0),
            (5, cat_id["Other Intangible Assets"], "marketed products", 88.7),
            (5, cat_id["Acquired In-Process Research and Development"], "animal ipr&d", 37.0),
        ]
    )

    # TransPharma (noise later date)
    asset_rows.extend(
        [
            (6, cat_id["Acquired In-Process Research and Development"], "osteoporosis transdermal", 120.3),
        ]
    )

    cur.executemany(
        """
        INSERT INTO acquisition_assets (acquisition_id, category_id, asset_name, amount)
        VALUES (?, ?, ?, ?);
        """,
        asset_rows,
    )

    # ------------------------------------------------------------------
    # Populate liabilities (only for colour – not used for the answer)
    # ------------------------------------------------------------------
    liability_rows = [
        (1, "long-term debt assumed", -275.6),
        (1, "deferred taxes", -583.5),
        (2, "pension deficit", -120.0),
        (4, "none", 0.0),
    ]
    cur.executemany(
        "INSERT INTO acquisition_liabilities (acquisition_id, liability_name, amount) VALUES (?, ?, ?);",
        liability_rows,
    )

    # ------------------------------------------------------------------
    # Insert some totally irrelevant fx rates / persons
    # ------------------------------------------------------------------
    fx_rows = [
        ("2007-01-29", "EUR", 1.296),
        ("2007-01-29", "GBP", 1.959),
        ("2007-04-30", "EUR", 1.363),
    ]
    cur.executemany("INSERT INTO fx_rates (date, currency, rate) VALUES (?, ?, ?);", fx_rows)

    person_rows = [
        (1, "John Doe", "CFO"),
        (2, "Jane Smith", "Controller"),
    ]
    cur.executemany("INSERT INTO persons (id, full_name, role) VALUES (?, ?, ?);", person_rows)

    # Commit & close
    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="Path of the SQLite file to create (will overwrite if exists)")
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()