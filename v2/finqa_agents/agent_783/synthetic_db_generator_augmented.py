import argparse
import sqlite3


###############################################################################
# Synthetic Finance DB (Augmented Version)
# ---------------------------------------
# Compared with the minimal version, this schema splits the information needed
# for the final answer across multiple tables and adds distractor data to make
# the reasoning path longer for an agent.
###############################################################################

def create_augmented_database(db_path: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # ------------------------------------------------------------------
    # Drop existing tables so the script is idempotent.
    # ------------------------------------------------------------------
    cur.executescript(
        """
        DROP TABLE IF EXISTS balance_sheet;
        DROP TABLE IF EXISTS investment_holdings;
        DROP TABLE IF EXISTS holding_attributes;
        """
    )

    # ------------------------------------------------------------------
    # 1. balance_sheet  – generic balance-sheet figures (multiple items).
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE balance_sheet (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            period_date   TEXT    NOT NULL,   -- ISO date (YYYY-MM-DD)
            item          TEXT    NOT NULL,   -- e.g. 'tangible_book_value'
            amount        REAL    NOT NULL,   -- numeric amount only
            unit          TEXT    NOT NULL    -- description of units (e.g. 'billion_usd')
        )
        """
    )

    # ------------------------------------------------------------------
    # 2. investment_holdings – separate table for various investment buckets.
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE investment_holdings (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            period_date   TEXT    NOT NULL,
            category      TEXT    NOT NULL,   -- e.g. 'cash_equivalents', 'mutual_fund_investments', etc.
            amount        REAL    NOT NULL,
            unit          TEXT    NOT NULL
        )
        """
    )

    # ------------------------------------------------------------------
    # 3. holding_attributes – metadata describing whether the category is liquid
    #    (this is used so the agent has to join two tables or perform two steps).
    # ------------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE holding_attributes (
            category      TEXT    PRIMARY KEY,
            is_liquid     INTEGER NOT NULL,   -- 1 = liquid, 0 = not liquid
            description   TEXT
        )
        """
    )

    # --------------------------------------------------------------
    # Insert the TRUE facts required for the final answer (2009-12-31)
    # --------------------------------------------------------------
    balance_sheet_rows = [
        ("2009-12-31", "tangible_book_value", 2.2, "billion_usd"),
        # distractor balance-sheet items
        ("2009-12-31", "total_assets", 4.7, "billion_usd"),
        ("2009-12-31", "total_liabilities", 1.8, "billion_usd"),
        ("2008-12-31", "tangible_book_value", 1.9, "billion_usd"),
    ]

    cur.executemany(
        "INSERT INTO balance_sheet (period_date, item, amount, unit) VALUES (?, ?, ?, ?)",
        balance_sheet_rows,
    )

    # --- Investment holdings for 2009-12-31 ---
    investment_rows_2009 = [
        ("2009-12-31", "cash_equivalents", 0.8, "billion_usd"),
        ("2009-12-31", "mutual_fund_investments", 0.6, "billion_usd"),
        # distractor, non-liquid holdings
        ("2009-12-31", "private_equity", 0.9, "billion_usd"),
        ("2009-12-31", "real_estate", 0.3, "billion_usd"),
    ]

    # Same categories for a prior period (distractor)
    investment_rows_2008 = [
        ("2008-12-31", "cash_equivalents", 0.7, "billion_usd"),
        ("2008-12-31", "mutual_fund_investments", 0.5, "billion_usd"),
    ]

    cur.executemany(
        "INSERT INTO investment_holdings (period_date, category, amount, unit) VALUES (?, ?, ?, ?)",
        investment_rows_2009 + investment_rows_2008,
    )

    # ------------------------------------------------------------------
    # Populate the holding_attributes reference table.
    # ------------------------------------------------------------------
    holding_attributes_rows = [
        ("cash_equivalents", 1, "Highly liquid assets such as treasury bills and money-market accounts"),
        ("mutual_fund_investments", 1, "Holdings in sponsored mutual funds"),
        ("private_equity", 0, "Illiquid long-term equity stakes"),
        ("real_estate", 0, "Physical properties and REIT holdings"),
    ]

    cur.executemany(
        "INSERT INTO holding_attributes (category, is_liquid, description) VALUES (?, ?, ?)",
        holding_attributes_rows,
    )

    conn.commit()
    conn.close()


###############################################################################
# CLI Entrypoint
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance sqlite database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented DB file will be stored.",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
