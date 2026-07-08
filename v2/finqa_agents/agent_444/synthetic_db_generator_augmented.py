import argparse
import sqlite3
from random import randint, choice, uniform
from datetime import datetime, timedelta

###############################################################################
#        Synthetic, *augmented* finance DB generator for share-issuance task  #
###############################################################################
#  Compared with the minimal database, the augmented version introduces       #
#  additional schema layers, entities and plenty of distracting data so that  #
#  an agent needs to understand which tables / rows are actually relevant.    #
#                                                                             #
#  ┌──────────────────────── synthetic_finance.db ───────────────────────────┐
#  │ companies                                                               │
#  │ ─────────────────────────────────────────────────────────────────────── │
#  │ id          INTEGER  PK                                                │
#  │ name        TEXT                                                       │
#  │ ticker      TEXT                                                       │
#  ├─────────────────────────────────────────────────────────────────────────┤
#  │ event_categories                                                       │
#  │ id          INTEGER  PK                                                │
#  │ category    TEXT     -- "issuance", "balance", "repurchase", …       │
#  ├─────────────────────────────────────────────────────────────────────────┤
#  │ events                                                                  │
#  │ id           INTEGER PK                                                │
#  │ company_id   INTEGER  FK → companies.id                                │
#  │ category_id  INTEGER  FK → event_categories.id                         │
#  │ event_date   TEXT     ISO-8601                                         │
#  │ description  TEXT                                                     │
#  ├─────────────────────────────────────────────────────────────────────────┤
#  │ issuance_details                                                        │
#  │ id          INTEGER  PK                                                │
#  │ event_id    INTEGER  FK → events.id                                    │
#  │ shares      INTEGER                                                    │
#  │ currency    TEXT     ("USD" …)                                          │
#  │ consideration TEXT   (cash / non-cash / mixed)                         │
#  └──────────────────────────────────────────────────────────────────────────┘
#                                                                             #
#  Only *issuance* events have a row in issuance_details.                     #
#                                                                             #
#  Six true Kraft-Heinz issuances (2014-2016) are stored exactly as in the    #
#  filing.  We additionally generate:                                         #
#     • A handful of *balance* snapshots for Kraft-Heinz (noise).             #
#     • Various non-related events (repurchases, dividends) for Kraft-Heinz.  #
#     • Random issuances and other events for *other* companies.              #
#                                                                             #
#  The correct answer (842 115 shares) remains obtainable by:                 #
#     1. Selecting Kraft-Heinz (companies).                                   #
#     2. Filtering events between 2014-01-01 and 2016-12-31 with              #
#        category = "issuance".                                              #
#     3. Summing shares from issuance_details.                                #
###############################################################################

KRAFT_ISSUANCES = [
    # shares,  iso-date,                                   description
    (178,    "2014-05-01", "Exercise of stock options – issuance of other stock awards and other"),
    (20480,  "2014-10-15", "Exercise of warrants"),
    (221666, "2014-11-30", "Issuance of common stock to sponsors"),
    (592898, "2015-07-02", "Acquisition of Kraft Foods Group Inc."),
    (2338,   "2016-03-18", "Exercise of stock options – issuance of other stock awards and other"),
    (4555,   "2016-09-25", "Exercise of stock options – issuance of other stock awards and other"),
]

OTHER_COMPANIES = [
    ("Acme Corp", "ACM"),
    ("Globex Inc", "GLX"),
    ("Initech", "INI"),
]

EVENT_CATEGORIES = [
    "issuance",
    "balance",
    "repurchase",
    "dividend",
    "merger",
]

def create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;
        
        DROP TABLE IF EXISTS issuance_details;
        DROP TABLE IF EXISTS events;
        DROP TABLE IF EXISTS event_categories;
        DROP TABLE IF EXISTS companies;

        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT NOT NULL,
            ticker  TEXT NOT NULL UNIQUE
        );

        CREATE TABLE event_categories (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            category  TEXT NOT NULL UNIQUE
        );

        CREATE TABLE events (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id   INTEGER NOT NULL,
            category_id  INTEGER NOT NULL,
            event_date   TEXT    NOT NULL, -- ISO date
            description  TEXT    NOT NULL,
            FOREIGN KEY(company_id)   REFERENCES companies(id),
            FOREIGN KEY(category_id)  REFERENCES event_categories(id)
        );

        CREATE TABLE issuance_details (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id      INTEGER NOT NULL UNIQUE,
            shares        INTEGER NOT NULL,
            currency      TEXT    NOT NULL,
            consideration TEXT    NOT NULL,
            FOREIGN KEY(event_id) REFERENCES events(id)
        );
        """
    )


def seed_static_data(conn: sqlite3.Connection) -> dict:
    """Insert deterministic data for companies & categories.

    Returns dicts with in-DB primary keys for further inserts.
    """
    cur = conn.cursor()

    # Companies ─ Kraft-Heinz plus distractors.
    cur.execute("INSERT INTO companies (name, ticker) VALUES (?, ?)", ("Kraft Heinz", "KHC"))
    kraft_id = cur.lastrowid

    company_ids = {"Kraft Heinz": kraft_id}
    for name, ticker in OTHER_COMPANIES:
        cur.execute("INSERT INTO companies (name, ticker) VALUES (?, ?)", (name, ticker))
        company_ids[name] = cur.lastrowid

    # Event categories.
    cat_ids = {}
    for cat in EVENT_CATEGORIES:
        cur.execute("INSERT INTO event_categories (category) VALUES (?)", (cat,))
        cat_ids[cat] = cur.lastrowid

    conn.commit()
    return {"companies": company_ids, "categories": cat_ids}


def insert_kraft_issuances(conn: sqlite3.Connection, ids: dict):
    """Seed the six real Kraft-Heinz issuances (2014-2016)."""
    kraft_id = ids["companies"]["Kraft Heinz"]
    issuance_cat = ids["categories"]["issuance"]

    cur = conn.cursor()
    for shares, iso_date, desc in KRAFT_ISSUANCES:
        cur.execute(
            """
            INSERT INTO events (company_id, category_id, event_date, description)
            VALUES (?, ?, ?, ?)
            """,
            (kraft_id, issuance_cat, iso_date, desc),
        )
        event_id = cur.lastrowid
        cur.execute(
            """
            INSERT INTO issuance_details (event_id, shares, currency, consideration)
            VALUES (?, ?, 'USD', ?)
            """,
            (event_id, shares, choice(["cash", "non-cash", "mixed"])),
        )
    conn.commit()


def insert_kraft_noise(conn: sqlite3.Connection, ids: dict):
    """Insert extra (irrelevant) events for Kraft Heinz to act as distractors."""
    kraft_id = ids["companies"]["Kraft Heinz"]
    cur = conn.cursor()

    # Balance snapshots (no issuance_details row attached)
    balance_cat = ids["categories"]["balance"]
    for year in (2013, 2014, 2015, 2016):
        cur.execute(
            "INSERT INTO events (company_id, category_id, event_date, description) VALUES (?,?,?,?,?)".replace(
                "?,?,?,?,?", "?, ?, ?, ?"),
            (kraft_id, balance_cat, f"{year}-12-31", f"Year-end balance snapshot {year}"),
        )

    # Share repurchases & dividends (noise)
    repurchase_cat = ids["categories"]["repurchase"]
    dividend_cat = ids["categories"]["dividend"]

    for _ in range(5):
        random_date = datetime(2014, 1, 1) + timedelta(days=randint(0, 365 * 3))
        cur.execute(
            "INSERT INTO events (company_id, category_id, event_date, description) VALUES (?, ?, ?, ?)",
            (kraft_id, repurchase_cat, random_date.date().isoformat(), "Open-market share repurchase"),
        )
    for _ in range(4):
        random_date = datetime(2014, 1, 1) + timedelta(days=randint(0, 365 * 3))
        cur.execute(
            "INSERT INTO events (company_id, category_id, event_date, description) VALUES (?, ?, ?, ?)",
            (kraft_id, dividend_cat, random_date.date().isoformat(), "Quarterly cash dividend"),
        )

    conn.commit()


def fabricate_other_company_data(conn: sqlite3.Connection, ids: dict):
    """Generate random events (including issuances) for unrelated companies."""
    cur = conn.cursor()
    issuance_cat = ids["categories"]["issuance"]
    other_cats = [ids["categories"][c] for c in EVENT_CATEGORIES if c != "issuance"]

    for name in OTHER_COMPANIES:
        cid = ids["companies"][name[0]]  # name[0] is the company string
        # Random 8-20 events per company between 2012-2018
        for _ in range(randint(8, 20)):
            year = randint(2012, 2018)
            date_str = f"{year}-{randint(1,12):02d}-{randint(1,28):02d}"
            if randint(1, 3) == 1:  # roughly 1/3 are issuances
                cat_id = issuance_cat
                shares = randint(1_000, 1_000_000)
                cur.execute(
                    "INSERT INTO events (company_id, category_id, event_date, description) VALUES (?, ?, ?, ?)",
                    (cid, cat_id, date_str, "Random issuance"),
                )
                event_id = cur.lastrowid
                cur.execute(
                    "INSERT INTO issuance_details (event_id, shares, currency, consideration) VALUES (?, ?, ?, ?)",
                    (event_id, shares, choice(["USD", "EUR", "JPY"]), choice(["cash", "non-cash", "mixed"])),
                )
            else:
                cat_id = choice(other_cats)
                cur.execute(
                    "INSERT INTO events (company_id, category_id, event_date, description) VALUES (?, ?, ?, ?)",
                    (cid, cat_id, date_str, "Random non-issuance event"),
                )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path for the SQLite database file"
    )
    args = parser.parse_args()

    conn = sqlite3.connect(args.output)
    try:
        create_schema(conn)
        ids = seed_static_data(conn)
        insert_kraft_issuances(conn, ids)
        insert_kraft_noise(conn, ids)
        fabricate_other_company_data(conn, ids)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
