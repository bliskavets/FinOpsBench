import argparse
import random
import sqlite3
from pathlib import Path
from typing import List, Tuple


##############################
#  Augmented DB construction #
##############################

def _create_schema(cur: sqlite3.Cursor):
    """Create a richer, multi-table schema that captures multiple acquisitions and
    a detailed break-down of intangible assets, including some distracting data
    points that are *not* needed to answer the target question.
    """
    # High-level list of acquisitions performed by the Company.
    cur.execute(
        """
        CREATE TABLE acquisitions (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT    UNIQUE NOT NULL,
            close_date   TEXT,
            description  TEXT
        )
        """
    )

    # Classic purchase-price–allocation (PPA) line items for every acquisition.
    cur.execute(
        """
        CREATE TABLE ppa_items (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id  INTEGER NOT NULL,
            item            TEXT    NOT NULL,
            value_thousands INTEGER NOT NULL,
            FOREIGN KEY (acquisition_id) REFERENCES acquisitions(id)
        )
        """
    )

    # Master list of intangible-asset categories that may appear in any PPA.
    cur.execute(
        """
        CREATE TABLE intangible_categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )

    # Mapping acquisition → intangible category → amount (in **millions** of USD).
    cur.execute(
        """
        CREATE TABLE intangible_amounts (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            acquisition_id  INTEGER NOT NULL,
            category_id     INTEGER NOT NULL,
            amount_millions REAL    NOT NULL,
            FOREIGN KEY (acquisition_id)  REFERENCES acquisitions(id),
            FOREIGN KEY (category_id)     REFERENCES intangible_categories(id)
        )
        """
    )

    # Amortisation policies (useful life, method, etc.) for each category.
    cur.execute(
        """
        CREATE TABLE amortization_policies (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id        INTEGER NOT NULL,
            method             TEXT    NOT NULL,
            useful_life_years  INTEGER NOT NULL,
            FOREIGN KEY (category_id) REFERENCES intangible_categories(id)
        )
        """
    )


def _seed_core_data(cur: sqlite3.Cursor):
    """Populate the DB with the Ghana Joint-Venture acquisition **plus** two noisy
    acquisitions so that agents need to actively reason about which records are
    relevant.
    """
    ###################################################
    # 1. Insert three different acquisitions
    ###################################################
    acquisitions: List[Tuple[str, str, str]] = [
        (
            "Ghana Joint Venture",
            "2011-12-23",
            "Acquisition of 1,856 communications sites in Ghana from MTN Group.",
        ),
        (
            "Brazil Portfolio 2012",
            "2012-07-15",
            "Acquisition of a portfolio of wireless sites in Brazil.",
        ),
        (
            "DataCenter Co 2013",
            "2013-03-01",
            "Purchase of a regional data-centre operator.",
        ),
    ]
    cur.executemany(
        "INSERT INTO acquisitions (name, close_date, description) VALUES (?,?,?)",
        acquisitions,
    )

    # Retrieve {name → id}
    cur.execute("SELECT id, name FROM acquisitions")
    acq_id_map = {name: acq_id for acq_id, name in cur.fetchall()}

    ###################################################
    # 2. Master list of intangible categories
    ###################################################
    categories = [
        "customer-related",
        "network location",
        "trade name",
        "software",
        "non-compete",
    ]
    cur.executemany("INSERT INTO intangible_categories (name) VALUES (?)", [(c,) for c in categories])

    # Retrieve {name → id}
    cur.execute("SELECT id, name FROM intangible_categories")
    cat_id_map = {name: cid for cid, name in cur.fetchall()}

    ###################################################
    # 3. Populate PPA items **for the GHANA JV** (the *relevant* acquisition)
    ###################################################
    ghana_id = acq_id_map["Ghana Joint Venture"]

    ghana_ppa = [
        (ghana_id, "non-current assets", 24_460),
        (ghana_id, "property and equipment", 138_959),
        (ghana_id, "intangible assets", 117_990),  # combined customer + network location
        (ghana_id, "other non-current liabilities", -18_195),
        (ghana_id, "goodwill", 47_481),
    ]
    cur.executemany(
        "INSERT INTO ppa_items (acquisition_id, item, value_thousands) VALUES (?,?,?)",
        ghana_ppa,
    )

    ghana_intangibles = [
        (ghana_id, cat_id_map["customer-related"], 80.0),
        (ghana_id, cat_id_map["network location"], 38.0),
    ]
    cur.executemany(
        "INSERT INTO intangible_amounts (acquisition_id, category_id, amount_millions) VALUES (?,?,?)",
        ghana_intangibles,
    )

    ###################################################
    # 4. Add two *decoy* acquisitions with randomised numbers
    ###################################################
    def _rand_thousands() -> int:
        """Return a random *thousands* figure between 5,000 and 200,000."""
        return random.randint(5_000, 200_000)

    noise_categories = ["trade name", "software", "non-compete"]

    for acq_name in ("Brazil Portfolio 2012", "DataCenter Co 2013"):
        acq_id = acq_id_map[acq_name]

        # Generic PPA lines (with no analytical value for the target question)
        intangible_total = _rand_thousands()
        ppa_noise = [
            (acq_id, "non-current assets", _rand_thousands()),
            (acq_id, "property and equipment", _rand_thousands()),
            (acq_id, "intangible assets", intangible_total),
            (acq_id, "other non-current liabilities", -_rand_thousands() // 10),
            (acq_id, "goodwill", _rand_thousands() // 2),
        ]
        cur.executemany(
            "INSERT INTO ppa_items (acquisition_id, item, value_thousands) VALUES (?,?,?)",
            ppa_noise,
        )

        # Split the total intangible value across random categories (in millions)
        remaining_m = intangible_total / 1_000.0
        random.shuffle(noise_categories)
        for idx, cat in enumerate(noise_categories):
            if idx == len(noise_categories) - 1:
                amt = round(remaining_m, 2)
            else:
                amt = round(random.uniform(0.5, remaining_m - 0.5), 2)
                remaining_m -= amt
            cur.execute(
                "INSERT INTO intangible_amounts (acquisition_id, category_id, amount_millions) VALUES (?,?,?)",
                (acq_id, cat_id_map[cat], amt),
            )

    ###################################################
    # 5. Amortisation policies (useful lives) for *all* categories
    ###################################################
    policy_rows = [
        (cat_id_map["customer-related"], "straight-line", 20),
        (cat_id_map["network location"], "straight-line", 20),
        (cat_id_map["trade name"], "straight-line", 15),
        (cat_id_map["software"], "straight-line", 3),
        (cat_id_map["non-compete"], "straight-line", 5),
    ]
    cur.executemany(
        "INSERT INTO amortization_policies (category_id, method, useful_life_years) VALUES (?,?,?)",
        policy_rows,
    )


######################################
#  User-facing entry-point generator #
######################################

def create_augmented_synthetic_db(db_path: Path):
    """(Re)build the SQLite database at *db_path* with an augmented schema and
    richer, partially distracting data.
    """
    if db_path.exists():
        db_path.unlink()  # ensure idempotency

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        _create_schema(cur)
        _seed_core_data(cur)
        conn.commit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate an augmented synthetic finance database containing multiple acquisitions and detailed intangible data."
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Destination path for the generated SQLite database.",
    )
    args = parser.parse_args()

    random.seed(42)  # reproducibility of the decoy numbers
    create_augmented_synthetic_db(Path(args.output))
