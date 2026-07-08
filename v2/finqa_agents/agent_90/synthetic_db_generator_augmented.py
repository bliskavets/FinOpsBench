import argparse
import sqlite3
from pathlib import Path

"""
Augmented synthetic database generator for the Entergy New Orleans money-pool question.

Compared with the original, the schema is normalised into three related tables in
order to increase the number of steps an agent must perform to ultimately obtain
annual money-pool receivable figures.  Additional decoy data (extra companies,
additional account types, and unrelated years) are inserted to enlarge the
search space and create potential distractions.
"""

# ---------------------------------------------------------------------------
# Helper – create tables
# ---------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor) -> None:
    """Create the augmented schema (companies, accounts, receivable_balances)."""

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS companies (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name    TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS accounts (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            company_id   INTEGER NOT NULL,
            account_type TEXT NOT NULL,   -- e.g. "Money Pool", "Credit Facility"
            account_code TEXT,            -- arbitrary identifier (may be NULL)
            description  TEXT,
            FOREIGN KEY (company_id) REFERENCES companies(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS receivable_balances (
            account_id INTEGER NOT NULL,
            year       INTEGER NOT NULL,
            amount_thousands INTEGER NOT NULL,
            PRIMARY KEY (account_id, year),
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        );
        """
    )

    # Helpful indices
    cur.execute("CREATE INDEX IF NOT EXISTS idx_accounts_company ON accounts(company_id);")
    cur.execute(
        "CREATE INDEX IF NOT EXISTS idx_receivable_account_year ON receivable_balances(account_id, year);"
    )


# ---------------------------------------------------------------------------
# Helper – insert rows
# ---------------------------------------------------------------------------

def _insert_data(cur: sqlite3.Cursor) -> None:
    """Populate the augmented DB with both relevant and decoy data."""

    # --- Companies ---------------------------------------------------------
    companies = [
        "Entergy New Orleans",
        "Entergy Louisiana",
        "UtilityCo Alpha",
        "Gulf Power TestCo",
    ]
    cur.executemany("INSERT OR IGNORE INTO companies(name) VALUES (?);", [(c,) for c in companies])

    # Obtain assigned IDs
    cur.execute("SELECT id, name FROM companies;")
    company_id_map = {name: cid for cid, name in cur.fetchall()}

    # --- Accounts ----------------------------------------------------------
    account_rows = []  # (company_id, account_type, account_code, description)

    # 1.  Money-pool account – the one actually needed for the answer
    account_rows.append(
        (
            company_id_map["Entergy New Orleans"],
            "Money Pool",
            "ENO_MP_001",
            "Intercompany money-pool receivable account",
        )
    )

    # 2.  A couple of additional (decoy) accounts for the same company
    account_rows.extend(
        [
            (
                company_id_map["Entergy New Orleans"],
                "Credit Facility",
                "ENO_CF_010",
                "Revolver credit facility balance",
            ),
            (
                company_id_map["Entergy New Orleans"],
                "Letters of Credit",
                "ENO_LOC_020",
                "Collateral postings via letters of credit",
            ),
        ]
    )

    # 3.  Accounts for other companies (noise)
    account_rows.extend(
        [
            (company_id_map["Entergy Louisiana"], "Money Pool", "EL_MP_001", "Intercompany money-pool receivable"),
            (company_id_map["UtilityCo Alpha"], "Money Pool", "UA_MP_900", "Synthetic money-pool position"),
        ]
    )

    cur.executemany(
        """
        INSERT INTO accounts (company_id, account_type, account_code, description)
        VALUES (?,?,?,?);
        """,
        account_rows,
    )

    # Fetch account IDs for convenience
    cur.execute(
        "SELECT id, company_id, account_type FROM accounts WHERE account_type = 'Money Pool';"
    )
    mp_account_map = {}  # (company_id) -> account_id (money-pool)
    for acc_id, comp_id, _ in cur.fetchall():
        mp_account_map[comp_id] = acc_id

    # --- Receivable balances ----------------------------------------------
    receivable_rows = []  # (account_id, year, amount_thousands)

    # A)  Key data for Entergy New Orleans money-pool account (years 2015 & 2016)
    eno_company_id = company_id_map["Entergy New Orleans"]
    eno_mp_account_id = mp_account_map[eno_company_id]
    receivable_rows.extend(
        [
            (eno_mp_account_id, 2015, 15_794),
            (eno_mp_account_id, 2016, 14_215),
            # Add some extra historical years (noise)
            (eno_mp_account_id, 2014, 442),
            (eno_mp_account_id, 2013, 4_737),
        ]
    )

    # B)  Decoy years for Entergy New Orleans credit facility & LOC accounts (not used)
    cur.execute(
        "SELECT id FROM accounts WHERE account_code = 'ENO_CF_010';"
    )
    eno_cf_id = cur.fetchone()[0]
    receivable_rows.extend(
        [
            (eno_cf_id, 2015, 0),
            (eno_cf_id, 2016, 0),
        ]
    )

    # C)  Data for other companies' money-pool accounts (noise)
    el_company_id = company_id_map["Entergy Louisiana"]
    el_mp_account_id = mp_account_map[el_company_id]
    receivable_rows.extend(
        [
            (el_mp_account_id, 2015, 8_300),
            (el_mp_account_id, 2016, 9_020),
        ]
    )

    ua_company_id = company_id_map["UtilityCo Alpha"]
    ua_mp_account_id = mp_account_map[ua_company_id]
    receivable_rows.extend(
        [
            (ua_mp_account_id, 2015, 1_200),
            (ua_mp_account_id, 2016, 1_350),
        ]
    )

    # D)  Even more distractor data: several random past/future years for other companies
    receivable_rows.extend(
        [
            (el_mp_account_id, 2017, 9_100),
            (ua_mp_account_id, 2014, 1_180),
            (ua_mp_account_id, 2017, 1_490),
        ]
    )

    cur.executemany(
        """
        INSERT OR REPLACE INTO receivable_balances (account_id, year, amount_thousands)
        VALUES (?,?,?);
        """,
        receivable_rows,
    )


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def create_db(output_path: Path):
    conn = sqlite3.connect(output_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB.")
    parser.add_argument(
        "--output",
        type=str,
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_db(Path(args.output))


if __name__ == "__main__":
    main()
