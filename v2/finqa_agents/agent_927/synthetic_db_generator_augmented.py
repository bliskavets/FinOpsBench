import argparse
import os
import random
import sqlite3
from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# Helpers for synthetic data generation (noise / distractors)
# ---------------------------------------------------------------------------
COMPANIES = [
    ("Entergy Texas", "Utilities"),
    ("Acme Industries", "Manufacturing"),
    ("Globex Corp", "Technology"),
    ("Initech LLC", "Services"),
    ("Umbrella Bio", "Healthcare"),
]

FACILITY_TYPES = ["Revolver", "Term Loan", "Letter of Credit", "Bridge"]

USD_CCY = "USD"


def _dates(start: str, count: int, step_days: int = 30):
    """Yield *count* ISO-formatted dates spaced *step_days* apart starting from *start*."""
    d = datetime.fromisoformat(start)
    for _ in range(count):
        yield d.strftime("%Y-%m-%d")
        d += timedelta(days=step_days)


# ---------------------------------------------------------------------------
# Core generator
# ---------------------------------------------------------------------------

def create_augmented_database(db_path: str):
    """Create a richer synthetic finance DB with several tables, extra companies
    and spurious data points. The correct answer for the Entergy Texas question
    remains encoded *exactly once* so that it can still be recovered via the
    augmented tool chain in a multi-hop fashion.
    """

    # Start from scratch for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ---------------------- Schema ----------------------------------------

    cur.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE companies (
            company_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            industry    TEXT
        );

        CREATE TABLE facilities (
            facility_id         INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id          INTEGER NOT NULL,
            facility_type       TEXT NOT NULL,
            description         TEXT,
            commitment_millions REAL NOT NULL,
            currency            TEXT NOT NULL,
            start_date          TEXT,
            end_date            TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(company_id)
        );

        -- Some facilities are split into tranches (to lengthen the reasoning path)
        CREATE TABLE facility_tranches (
            tranche_id          INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_id         INTEGER NOT NULL,
            tranche_letter      TEXT NOT NULL,
            commitment_millions REAL NOT NULL,
            currency            TEXT NOT NULL,
            FOREIGN KEY (facility_id) REFERENCES facilities(facility_id)
        );

        -- Utilisation events – can be cash borrowings or LCs
        CREATE TABLE utilisations (
            utilisation_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            tranche_id          INTEGER NOT NULL,
            utilisation_date    TEXT NOT NULL,
            utilisation_type    TEXT NOT NULL,      -- e.g. cash_borrowing, letter_of_credit
            amount_millions     REAL NOT NULL,
            FOREIGN KEY (tranche_id) REFERENCES facility_tranches(tranche_id)
        );

        -- FX rates table (not required for the task but adds noise)
        CREATE TABLE exchange_rates (
            fx_date   TEXT NOT NULL,
            currency  TEXT NOT NULL,
            usd_rate  REAL NOT NULL,
            PRIMARY KEY (fx_date, currency)
        );

        -- Covenant table (pure distraction)
        CREATE TABLE covenants (
            covenant_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            facility_id   INTEGER,
            covenant_type TEXT,
            threshold     REAL,
            FOREIGN KEY (facility_id) REFERENCES facilities(facility_id)
        );
        """
    )

    # ---------------------- Seed Data -------------------------------------

    # Insert companies
    company_id_map = {}
    for name, industry in COMPANIES:
        cur.execute("INSERT INTO companies (name, industry) VALUES (?, ?);", (name, industry))
        company_id_map[name] = cur.lastrowid

    # Helper to add facility + single tranche + optional utilisation history
    def add_facility(company_name: str, ftype: str, desc: str, commit: float, start: str, end: str,
                     tranche_letter: str = "A", utilisation_events=None):
        cid = company_id_map[company_name]
        cur.execute(
            """INSERT INTO facilities (company_id, facility_type, description, commitment_millions, currency, start_date, end_date)
                VALUES (?, ?, ?, ?, ?, ?, ?);""",
            (cid, ftype, desc, commit, USD_CCY, start, end),
        )
        fid = cur.lastrowid

        cur.execute(
            """INSERT INTO facility_tranches (facility_id, tranche_letter, commitment_millions, currency)
                VALUES (?, ?, ?, ?);""",
            (fid, tranche_letter, commit, USD_CCY),
        )
        tid = cur.lastrowid

        if utilisation_events:
            for u_date, u_type, amt in utilisation_events:
                cur.execute(
                    """INSERT INTO utilisations (tranche_id, utilisation_date, utilisation_type, amount_millions)
                        VALUES (?, ?, ?, ?);""",
                    (tid, u_date, u_type, amt),
                )
        return fid

    # 1) True facility relevant to the task -------------------------------------------------
    add_facility(
        company_name="Entergy Texas",
        ftype="Revolver",
        desc="August 2021 Credit Facility",  # will be searched via keyword
        commit=150.0,
        start="2016-08-15",
        end="2021-08-31",
        utilisation_events=[
            ("2016-12-31", "letter_of_credit", 4.7),  # the value we need
            # some other random date utilisations to distract
            ("2017-06-30", "cash_borrowing", 25.0),
        ],
    )

    # 2) Additional facilities for Entergy Texas (distractors) -------------
    add_facility(
        company_name="Entergy Texas",
        ftype="Term Loan",
        desc="2024 Term Loan B",
        commit=200.0,
        start="2020-03-15",
        end="2024-03-15",
        utilisation_events=[
            ("2023-12-31", "cash_borrowing", 180.0),
        ],
    )

    add_facility(
        company_name="Entergy Texas",
        ftype="Revolver",
        desc="Legacy Credit Facility (matures 2019)",
        commit=100.0,
        start="2014-01-01",
        end="2019-12-31",
        utilisation_events=[
            ("2016-12-31", "letter_of_credit", 10.0),  # same date but wrong facility
        ],
    )

    # 3) Facilities for other companies ------------------------------------
    random.seed(42)
    for other in [c for c in COMPANIES if c[0] != "Entergy Texas"]:
        for _ in range(random.randint(1, 3)):
            desc = f"{random.choice(['Spring', 'Autumn', 'General'])} {random.randint(2018, 2025)} Revolver"
            commit = random.choice([50, 75, 120, 300])
            start_year = random.randint(2016, 2022)
            start_date = f"{start_year}-01-15"
            end_date = f"{start_year + 5}-01-15"
            utilisation_events = []
            # occasionally generate utilisations
            if random.random() < 0.7:
                utilisation_events = [
                    (d, random.choice(["cash_borrowing", "letter_of_credit"]), random.uniform(5, commit))
                    for d in _dates(start_date, random.randint(1, 4))
                ]
            add_facility(
                company_name=other[0],
                ftype=random.choice(FACILITY_TYPES),
                desc=desc,
                commit=commit,
                start=start_date,
                end=end_date,
                utilisation_events=utilisation_events,
            )

    # 4) FX rates (USD always 1; noise for others) -------------------------
    for d in _dates("2016-12-30", 400, 1):  # ~13 months
        cur.execute("INSERT INTO exchange_rates (fx_date, currency, usd_rate) VALUES (?, ?, ?);", (d, "USD", 1.0))
        # add some non-USD currencies
        if random.random() < 0.2:
            cur.execute(
                "INSERT INTO exchange_rates (fx_date, currency, usd_rate) VALUES (?, ?, ?);",
                (d, "EUR", random.uniform(1.05, 1.20)),
            )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an augmented synthetic_finance.db with richer structure & noise.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
