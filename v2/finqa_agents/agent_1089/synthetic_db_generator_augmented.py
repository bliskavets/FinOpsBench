import argparse
import random
import sqlite3
from pathlib import Path


###############################################################################
# Augmented synthetic *finance* database generator                           #
# ------------------------------------------------------------------------- #
# Goals                                                                      #
#   • Retain all key information required to compute the *average buy-back   #
#     price in 2015* (cash → 3.1 bn; shares → 15.2 m).                       #
#   • Increase environment complexity so the desired numbers are now buried  #
#     within a broader corporate-actions schema and surrounded by distractor #
#     data.                                                                  #
###############################################################################

def create_schema(cur: sqlite3.Cursor):
    """Create an augmented schema with multiple interconnected tables."""
    # Clean slate ──────────────────────────────────────────────────────────
    cur.executescript(
        """
        DROP TABLE IF EXISTS buyback_cash;
        DROP TABLE IF EXISTS buyback_shares;
        DROP TABLE IF EXISTS corporate_actions;
        DROP TABLE IF EXISTS dividends;
        DROP TABLE IF EXISTS market_prices;
        """
    )

    # Core tables (answer lives here) ──────────────────────────────────────
    cur.execute(
        """
        CREATE TABLE corporate_actions (
            id           INTEGER PRIMARY KEY,
            year         INTEGER NOT NULL,
            action_type  TEXT    NOT NULL, -- e.g. 'repurchase', 'dividend', ...
            description  TEXT
        );
        """
    )

    # Cash component of buy-backs; linked to *corporate_actions*
    cur.execute(
        """
        CREATE TABLE buyback_cash (
            id             INTEGER PRIMARY KEY,
            action_id      INTEGER  NOT NULL,
            amount_billion REAL     NOT NULL,  -- billions USD
            FOREIGN KEY(action_id) REFERENCES corporate_actions(id)
        );
        """
    )

    # Share-count component of buy-backs; linked similarly
    cur.execute(
        """
        CREATE TABLE buyback_shares (
            id               INTEGER PRIMARY KEY,
            action_id        INTEGER  NOT NULL,
            shares_million   REAL     NOT NULL,  -- millions of shares
            FOREIGN KEY(action_id) REFERENCES corporate_actions(id)
        );
        """
    )

    # Distractor tables (not used in the correct plan, but plausible) ─────
    cur.execute(
        """
        CREATE TABLE dividends (
            id            INTEGER PRIMARY KEY,
            year          INTEGER NOT NULL,
            cash_billion  REAL    NOT NULL,
            per_share     REAL    NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE market_prices (
            id          INTEGER PRIMARY KEY,
            trade_date  TEXT    NOT NULL,
            open        REAL    NOT NULL,
            close       REAL    NOT NULL
        );
        """
    )


def populate_data(cur: sqlite3.Cursor):
    """Insert deterministic yet noisy data into each table."""
    random.seed(42)  # reproducibility

    # ------------------------------------------------------------------
    # 1. Corporate actions for 2010-2020 (incl. the repurchases we need)
    # ------------------------------------------------------------------
    corp_actions_rows = []  # will hold tuples (id, year, type, desc)
    pk_seq = 1
    for yr in range(2010, 2021):
        # For each year create a random mix of actions. Guarantee a *repurchase*
        # only for 2014-2016 (per narrative). Other years get random action mix.
        action_types = [
            "dividend",
            "issuance",
            "repurchase" if yr in (2014, 2015, 2016) else "split",
        ]
        for act in action_types:
            corp_actions_rows.append(
                (pk_seq, yr, act, f"Synthetic {act} action in {yr}")
            )
            pk_seq += 1

    cur.executemany(
        "INSERT INTO corporate_actions (id, year, action_type, description) VALUES (?,?,?,?);",
        corp_actions_rows,
    )

    # Helper: map (year, action_type) → action_id for easy FK insertion
    cur.execute(
        "SELECT id, year, action_type FROM corporate_actions;"
    )
    mapping = {(row[1], row[2]): row[0] for row in cur.fetchall()}

    # ------------------------------------------------------------------
    # 2. Populate *buyback_cash* and *buyback_shares* ONLY for repurchases
    # ------------------------------------------------------------------
    buybacks_details = {
        # year: (cash_billion, shares_million)
        2014: (1.9, 11.5),
        2015: (3.1, 15.2),  # ← the target values
        2016: (2.1, 8.9),
    }

    cash_rows, share_rows = [], []
    cash_pk, share_pk = 1, 1
    for yr, (cash, shares) in buybacks_details.items():
        action_id = mapping[(yr, "repurchase")]
        cash_rows.append((cash_pk, action_id, cash))
        share_rows.append((share_pk, action_id, shares))
        cash_pk += 1
        share_pk += 1

    cur.executemany(
        "INSERT INTO buyback_cash (id, action_id, amount_billion) VALUES (?,?,?);",
        cash_rows,
    )
    cur.executemany(
        "INSERT INTO buyback_shares (id, action_id, shares_million) VALUES (?,?,?);",
        share_rows,
    )

    # ------------------------------------------------------------------
    # 3. Distractor data for *dividends* table
    # ------------------------------------------------------------------
    div_rows = [
        (yr, round(random.uniform(1.5, 3.0), 2), round(random.uniform(5.0, 8.0), 2))
        for yr in range(2010, 2021)
    ]
    cur.executemany(
        "INSERT INTO dividends (year, cash_billion, per_share) VALUES (?,?,?);",
        div_rows,
    )

    # ------------------------------------------------------------------
    # 4. Distractor intraday *market_prices* data (limited sample)
    # ------------------------------------------------------------------
    prices_rows = []
    trade_id = 1
    for yr in [2014, 2015, 2016]:
        for month in range(1, 4):  # just Jan-Mar each year
            date_str = f"{yr}-{month:02d}-15"
            open_p = round(random.uniform(80, 150), 2)
            close_p = round(open_p + random.uniform(-5, 5), 2)
            prices_rows.append((trade_id, date_str, open_p, close_p))
            trade_id += 1

    cur.executemany(
        "INSERT INTO market_prices (id, trade_date, open, close) VALUES (?,?,?,?);",
        prices_rows,
    )


def create_database(db_path: str):
    """(Re)create the augmented SQLite database."""
    # Ensure directory exists
    Path(db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    create_schema(cur)
    populate_data(cur)

    conn.commit()
    conn.close()


def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance DB")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="File path for the SQLite database (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    create_database(args.output)
    print(f"Augmented synthetic DB written to {args.output}")


if __name__ == "__main__":
    main()
