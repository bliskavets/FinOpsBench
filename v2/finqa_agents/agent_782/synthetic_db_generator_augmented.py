import argparse
import sqlite3
from pathlib import Path
from random import randint, choice, random
from datetime import datetime, timedelta


def _create_schema(cur):
    cur.executescript(
        """
        DROP TABLE IF EXISTS security_values;
        DROP TABLE IF EXISTS securities;
        DROP TABLE IF EXISTS issuers;

        CREATE TABLE issuers (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT UNIQUE NOT NULL
        );

        /* Each financial instrument ( note / bond / swap / equity-linked etc. ) */
        CREATE TABLE securities (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            issuer_id     INTEGER NOT NULL,
            issue_date    TEXT NOT NULL,   -- ISO yyyy-mm-dd
            security_type TEXT NOT NULL,   -- "note", "bond", "swap", …
            series        TEXT,
            FOREIGN KEY (issuer_id) REFERENCES issuers(id)
        );

        CREATE TABLE security_values (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            security_id     INTEGER NOT NULL,
            currency        TEXT NOT NULL DEFAULT 'USD',
            value_thousand  INTEGER NOT NULL,          -- value expressed in thousands of the currency
            FOREIGN KEY (security_id) REFERENCES securities(id)
        );
        """
    )


def _insert_reference_data(cur):
    """Insert the key rows that are required to answer the question together with distractors."""
    # ------------------------------------------------------------------
    # 1. issuers
    # ------------------------------------------------------------------
    issuers = ["Kilimanjaro", "Everest", "Olympus", "Poseidon"]
    for name in issuers:
        cur.execute("INSERT INTO issuers(name) VALUES (?)", (name,))

    cur.execute("SELECT id, name FROM issuers")
    issuer_id_map = {name: iid for iid, name in cur.fetchall()}

    # ------------------------------------------------------------------
    # 2. Insert the *real* Kilimanjaro note issuances (required for answer)
    # ------------------------------------------------------------------
    k_id = issuer_id_map["Kilimanjaro"]
    must_have_notes = [
        ("2014-04-24", "note", "series 2014-1", 450_000),
        ("2014-11-18", "note", "series 2014-2", 500_000),
        ("2015-12-01", "note", "series 2015-1", 625_000),
        ("2017-04-13", "note", "series 2017-1", 950_000),
        ("2017-04-13", "note", "series 2017-2", 300_000),
    ]
    for date, typ, series, value in must_have_notes:
        cur.execute(
            "INSERT INTO securities(issuer_id, issue_date, security_type, series) VALUES (?,?,?,?)",
            (k_id, date, typ, series),
        )
        sec_id = cur.lastrowid
        cur.execute(
            "INSERT INTO security_values(security_id, currency, value_thousand) VALUES (?,?,?)",
            (sec_id, "USD", value),
        )

    # ------------------------------------------------------------------
    # 3. Insert **distractor** data to make the environment noisier
    # ------------------------------------------------------------------
    def random_date(year):
        start = datetime(int(year), 1, 1)
        end = datetime(int(year), 12, 31)
        delta = end - start
        return (start + timedelta(days=randint(0, delta.days))).strftime("%Y-%m-%d")

    types = ["note", "bond", "swap", "equity"]
    for issuer_name in issuers:
        iid = issuer_id_map[issuer_name]
        for y in range(2013, 2019):
            # create 3 random securities per year per issuer (except the ones we already added)
            for _ in range(3):
                date = random_date(y)
                typ = choice(types)
                series = f"series {y}-{randint(1,9)}"
                value = randint(20_000, 1_000_000)
                cur.execute(
                    "INSERT INTO securities(issuer_id, issue_date, security_type, series) VALUES (?,?,?,?)",
                    (iid, date, typ, series),
                )
                sec_id = cur.lastrowid
                cur.execute(
                    "INSERT INTO security_values(security_id, currency, value_thousand) VALUES (?,?,?)",
                    (sec_id, "USD", value),
                )


def create_database(path: str):
    """Create an augmented SQLite database including relevant and distractor data."""
    Path(path).expanduser().parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_reference_data(cur)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB.")
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path where the DB will be stored"
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Augmented synthetic database created at {args.output}")


if __name__ == "__main__":
    main()