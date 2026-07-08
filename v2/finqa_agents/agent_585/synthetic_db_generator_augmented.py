import argparse
import os
import sqlite3
from datetime import datetime


def create_database(db_path: str):
    """Creates a more elaborate synthetic finance DB with several tables
    that model companies, their share classes and dividend policies.

    Tables
    ======
    1. companies (id, name, ticker)
    2. share_classes (id, company_id, class_name, security_type, is_active)
    3. dividend_policies (
            id,
            share_class_id,
            policy_start_year,
            policy_end_year,
            annual_dividend_millions
       )

    Only a subset of the rows are actually needed to answer the question,
    but a larger set is inserted to add noise and increase reasoning depth.
    """

    # Re-create database from scratch every time
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # 1) Schema definitions
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            ticker TEXT
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE share_classes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id INTEGER NOT NULL,
            class_name TEXT NOT NULL,
            security_type TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY(company_id) REFERENCES companies(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE dividend_policies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            share_class_id INTEGER NOT NULL,
            policy_start_year INTEGER NOT NULL,
            policy_end_year INTEGER NOT NULL,
            annual_dividend_millions REAL NOT NULL,
            FOREIGN KEY(share_class_id) REFERENCES share_classes(id)
        );
        """
    )

    # ------------------------------------------------------------------
    # 2) Insert data
    # ------------------------------------------------------------------

    # Companies ---------------------------------------------------------
    companies = [
        ("Celanese", "CE"),
        ("Acme Industrial", "ACM"),
        ("Globex Corporation", "GLX"),
    ]
    cur.executemany("INSERT INTO companies (name, ticker) VALUES (?, ?);", companies)

    # Lookup map for FK use
    cur.execute("SELECT id, name FROM companies;")
    company_id_map = {name: cid for cid, name in cur.fetchall()}

    # Share classes -----------------------------------------------------
    share_classes = [
        # Celanese
        (company_id_map["Celanese"], "Series A Common Stock", "Common", 1),
        (company_id_map["Celanese"], "Series B Common Stock", "Common", 0),  # inactive / not issued
        (company_id_map["Celanese"], "4.25% Convertible Perpetual Preferred Stock", "Preferred", 1),
        # Acme
        (company_id_map["Acme Industrial"], "Class A Voting Shares", "Common", 1),
        # Globex
        (company_id_map["Globex Corporation"], "Series A Common Stock", "Common", 1),
    ]
    cur.executemany(
        "INSERT INTO share_classes (company_id, class_name, security_type, is_active) VALUES (?,?,?,?);",
        share_classes,
    )

    # Build share_class id map
    cur.execute("SELECT id, company_id, class_name FROM share_classes;")
    share_map = {}
    for sid, cid, cname in cur.fetchall():
        company_name = [k for k, v in company_id_map.items() if v == cid][0]
        share_map[(company_name, cname)] = sid

    # Dividend policies -------------------------------------------------
    policies = [
        # Celanese
        (share_map[("Celanese", "Series A Common Stock")], 2005, 2007, 25.0),  # <-- target row
        (share_map[("Celanese", "Series A Common Stock")], 2010, 2012, 30.0),  # distractor newer policy
        (share_map[("Celanese", "Series B Common Stock")], 2005, 2007, 0.0),  # not issued
        (share_map[("Celanese", "4.25% Convertible Perpetual Preferred Stock")], 2005, 2007, 10.0),
        # Acme
        (share_map[("Acme Industrial", "Class A Voting Shares")], 2004, 2006, 5.0),
        (share_map[("Acme Industrial", "Class A Voting Shares")], 2007, 2009, 6.0),
        # Globex
        (share_map[("Globex Corporation", "Series A Common Stock")], 2005, 2008, 12.5),
    ]
    cur.executemany(
        """
        INSERT INTO dividend_policies (share_class_id, policy_start_year, policy_end_year, annual_dividend_millions)
        VALUES (?,?,?,?);
        """,
        policies,
    )

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite database")
    parser.add_argument("--output", default="synthetic_finance.db", help="Target path for the SQLite DB file")
    args = parser.parse_args()

    create_database(args.output)


if __name__ == "__main__":
    main()
