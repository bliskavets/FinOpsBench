import argparse
import sqlite3
import os


def create_database(db_path: str):
    """Create a richer SQLite database that models companies, peer groups,
    memberships and yearly cumulative returns.
    """
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Drop existing tables so the script is idempotent
    # ------------------------------------------------------------------
    for tbl in [
        "cumulative_returns",
        "peer_group_members",
        "peer_groups",
        "companies",
    ]:
        cur.execute(f"DROP TABLE IF EXISTS {tbl}")

    # ------------------------------------------------------------------
    # Create the core schema
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT    NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE peer_groups (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT    NOT NULL UNIQUE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE peer_group_members (
            peer_group_id INTEGER NOT NULL,
            company_id     INTEGER NOT NULL,
            start_year     INTEGER NOT NULL,
            end_year       INTEGER,
            PRIMARY KEY (peer_group_id, company_id, start_year),
            FOREIGN KEY (peer_group_id) REFERENCES peer_groups(id),
            FOREIGN KEY (company_id)   REFERENCES companies(id)
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE cumulative_returns (
            company_id       INTEGER NOT NULL,
            year             INTEGER NOT NULL,
            cumulative_value REAL    NOT NULL,
            PRIMARY KEY (company_id, year),
            FOREIGN KEY (company_id) REFERENCES companies(id)
        )
        """
    )

    # ------------------------------------------------------------------
    # Populate companies
    # ------------------------------------------------------------------
    companies = [
        "cme group inc.",
        "intercontinentalexchange, inc.",
        "nyse euronext",
        "nasdaq omx group inc.",
        "cboe holdings, inc.",
        # Additional noise companies unrelated to the final answer
        "london stock exchange",
        "tmx group",
        "bats global markets",
    ]

    company_ids = {}
    for name in companies:
        cur.execute("INSERT INTO companies(name) VALUES (?)", (name,))
        company_ids[name] = cur.lastrowid

    # ------------------------------------------------------------------
    # Populate peer groups
    # ------------------------------------------------------------------
    peer_groups = ["old peer group", "new peer group"]
    peer_group_ids = {}
    for name in peer_groups:
        cur.execute("INSERT INTO peer_groups(name) VALUES (?)", (name,))
        peer_group_ids[name] = cur.lastrowid

    # ------------------------------------------------------------------
    # Define group memberships (all start in 2006 and are open-ended)
    # ------------------------------------------------------------------
    old_members = [
        "intercontinentalexchange, inc.",
        "nyse euronext",
        "nasdaq omx group inc.",
    ]
    new_members = old_members + ["cboe holdings, inc."]

    for member in old_members:
        cur.execute(
            "INSERT INTO peer_group_members(peer_group_id, company_id, start_year, end_year)"
            " VALUES (?,?,?,NULL)",
            (peer_group_ids["old peer group"], company_ids[member], 2006),
        )

    for member in new_members:
        cur.execute(
            "INSERT INTO peer_group_members(peer_group_id, company_id, start_year, end_year)"
            " VALUES (?,?,?,NULL)",
            (peer_group_ids["new peer group"], company_ids[member], 2006),
        )

    # ------------------------------------------------------------------
    # Populate cumulative returns
    # ------------------------------------------------------------------
    returns_data = {
        "cme group inc.": {
            2006: 139.48,
            2007: 188.81,
            2008: 58.66,
            2009: 96.37,
            2010: 93.73,
        },
        # Members of both peer groups
        "intercontinentalexchange, inc.": {
            2006: 155.58,
            2007: 190.78,
            2008: 72.25,
            2009: 76.11,
            2010: 90.12,
        },
        "nyse euronext": {
            2006: 155.58,
            2007: 190.78,
            2008: 72.25,
            2009: 76.11,
            2010: 85.20,
        },
        "nasdaq omx group inc.": {
            2006: 155.58,
            2007: 190.78,
            2008: 72.25,
            2009: 76.11,
            2010: 89.50,
        },
        "cboe holdings, inc.": {
            2006: 155.58,  # Simplification; CBOE IPO in 2010 in reality
            2007: 190.78,
            2008: 72.25,
            2009: 76.11,
            2010: 85.62,
        },
        # Noise companies — have no influence on the final answer
        "london stock exchange": {
            2006: 120.11,
            2007: 118.76,
            2008: 60.05,
            2009: 80.30,
            2010: 95.40,
        },
        "tmx group": {
            2006: 110.00,
            2007: 140.00,
            2008: 70.00,
            2009: 90.00,
            2010: 100.00,
        },
        "bats global markets": {
            2006: 130.00,
            2007: 150.00,
            2008: 75.00,
            2009: 85.00,
            2010: 110.00,
        },
    }

    for company_name, yearly_data in returns_data.items():
        cid = company_ids[company_name]
        for yr, val in yearly_data.items():
            cur.execute(
                "INSERT INTO cumulative_returns(company_id, year, cumulative_value) VALUES (?,?,?)",
                (cid, yr, val),
            )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be written.",
    )
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
