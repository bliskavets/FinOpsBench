import sqlite3, argparse, random, os

"""
Augmented synthetic database generator for the State-Street liquidity scenario.
Compared with the minimal generator, this version introduces several extra
entities and a significantly larger amount of noise rows so that the path to
retrieve the pieces of information required to answer the question is longer
and therefore harder for an autonomous agent.

Schema (augmented)
------------------
1. banks
   id      INTEGER  PRIMARY-KEY
   name    TEXT UNIQUE NOT NULL

2. deposit_types
   id      INTEGER  PRIMARY-KEY
   name    TEXT UNIQUE NOT NULL

3. deposit_balances
   id               INTEGER PRIMARY KEY
   bank_id          INTEGER NOT NULL   -- FK → banks.id
   deposit_type_id  INTEGER NOT NULL   -- FK → deposit_types.id
   year             INTEGER NOT NULL
   amount_million   INTEGER NOT NULL   -- stored in whole millions USD

The *answer* still lives in deposit_balances but now it is connected through two
foreign keys.  Furthermore, many irrelevant rows are added:
• Multiple fictitious banks
• Multiple deposit types
• Data for six years (2015-2020)
• Random amounts for every non-essential combination
"""

def create_schema(cur):
    cur.execute(
        """
        CREATE TABLE banks (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE deposit_types (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE deposit_balances (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            bank_id          INTEGER NOT NULL,
            deposit_type_id  INTEGER NOT NULL,
            year             INTEGER NOT NULL,
            amount_million   INTEGER NOT NULL,
            FOREIGN KEY (bank_id) REFERENCES banks(id),
            FOREIGN KEY (deposit_type_id) REFERENCES deposit_types(id)
        );
        """
    )

def seed_reference_tables(cur):
    banks = [
        "State Street Corporation",  # the only *true* bank required
        "Bank of Springfield",
        "Union Federal Trust",
        "First National Holdings",
        "Tri-County Community Bank",
    ]
    cur.executemany("INSERT INTO banks (name) VALUES (?);", [(b,) for b in banks])

    deposit_types = [
        "client deposits",
        "wholesale cds",
        "total deposits",
        "retail savings",
        "commercial deposits",
    ]
    cur.executemany(
        "INSERT INTO deposit_types (name) VALUES (?);",
        [(d,) for d in deposit_types],
    )


def id_for(cur, table: str, name: str) -> int:
    cur.execute(f"SELECT id FROM {table} WHERE name = ?;", (name,))
    row = cur.fetchone()
    return row[0]


def seed_balances(cur):
    # years range 2015-2020
    years = list(range(2015, 2021))

    # helper caches
    state_street_id = id_for(cur, "banks", "State Street Corporation")
    client_deposit_type_id = id_for(cur, "deposit_types", "client deposits")

    # Insert *true* datapoints for State Street client deposits 2017 & 2018
    true_rows = [
        # (bank_id, deposit_type_id, year, amount_million)
        (state_street_id, client_deposit_type_id, 2017, 176_693),
        (state_street_id, client_deposit_type_id, 2018, 180_149),
    ]

    cur.executemany(
        """
        INSERT INTO deposit_balances (bank_id, deposit_type_id, year, amount_million)
        VALUES (?,?,?,?);
        """,
        true_rows,
    )

    # ------------------------------------------------------------------
    # Add *noise* rows: every combination for all banks / deposit types /
    # years EXCEPT for the two true rows (they already exist) will be
    # populated with random synthetic amounts.
    # ------------------------------------------------------------------
    cur.execute("SELECT id FROM banks;")
    bank_ids = [r[0] for r in cur.fetchall()]
    cur.execute("SELECT id FROM deposit_types;")
    dep_type_ids = [r[0] for r in cur.fetchall()]

    for b_id in bank_ids:
        for dt_id in dep_type_ids:
            for yr in years:
                # skip the rows we have already inserted with the real numbers
                if (
                    b_id == state_street_id
                    and dt_id == client_deposit_type_id
                    and yr in (2017, 2018)
                ):
                    continue
                # craft a pseudo-realistic random amount
                base = random.randint(50_000, 300_000)
                noise = random.randint(-5_000, 5_000)
                amount = max(1, base + noise)
                cur.execute(
                    """
                    INSERT INTO deposit_balances (bank_id, deposit_type_id, year, amount_million)
                    VALUES (?,?,?,?);
                    """,
                    (b_id, dt_id, yr, amount),
                )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="synthetic_finance.db", help="Path to SQLite DB to create"
    )
    args = parser.parse_args()

    # remove pre-existing file so reruns start fresh
    if os.path.exists(args.output):
        os.remove(args.output)

    conn = sqlite3.connect(args.output)
    cur = conn.cursor()

    create_schema(cur)
    seed_reference_tables(cur)
    seed_balances(cur)

    conn.commit()
    conn.close()
    print(f"Augmented synthetic DB created at {args.output}")


if __name__ == "__main__":
    main()