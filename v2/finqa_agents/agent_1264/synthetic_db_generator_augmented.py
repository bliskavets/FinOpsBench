import argparse
import os
import sqlite3
from typing import List, Tuple

###############################################################################
# Synthetic DB (augmented version)                                            #
###############################################################################


def _exec_script(cur: sqlite3.Cursor, script: str):
    """Helper that executes a multi-line SQL script (DDL or DML)."""
    cur.executescript(script)


# --------------------------------------------------------------------------- #
# Table specification                                                         #
# --------------------------------------------------------------------------- #
# We deliberately make the schema more elaborate than the minimal version so  #
# that agents have to perform multi-step reasoning / aggregation.             #
#                                                                             #
# 1. equity_revenue_breakdown                                                 #
#      Stores *individual* revenue sources that, taken together, constitute   #
#      the reported net revenues within the Investing & Lending segment.      #
#                                                                             #
# 2. investments & investment_gains                                           #
#      Split across two tables to require a join. `investments` carries meta  #
#      information, while `investment_gains` stores yearly gains/losses.      #
###############################################################################

DDL_SCRIPT = """
CREATE TABLE equity_revenue_breakdown (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    year            INTEGER NOT NULL,
    source          TEXT    NOT NULL, -- e.g. "net_revenues_from_equity_securities"
    amount_billion  REAL    NOT NULL  -- amount expressed in *billions* USD
);

CREATE TABLE investments (
    investment_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,
    investment_type TEXT    NOT NULL   -- e.g. 'private_equity', 'public_equity', 'debt'
);

CREATE TABLE investment_gains (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    investment_id   INTEGER NOT NULL,
    year            INTEGER NOT NULL,
    gain_billion    REAL    NOT NULL,  -- positive = gain, negative = loss
    FOREIGN KEY (investment_id) REFERENCES investments (investment_id)
);
"""

###############################################################################
# Data insertion helpers                                                      #
###############################################################################

def _insert_equity_revenue_rows(cur: sqlite3.Cursor):
    """Populate `equity_revenue_breakdown` with data for several years."""
    rows: List[Tuple[int, str, float]] = [
        # ---- RELEVANT ROW (needed for final answer) ----
        (2017, "net_revenues_from_equity_securities", 4.58),
        # ---- Distractor rows -------------------------------------------------
        (2017, "dividends", 0.12),
        (2017, "fees", 0.07),
        (2016, "net_revenues_from_equity_securities", 2.57),
        (2015, "net_revenues_from_equity_securities", 3.78),
        (2018, "net_revenues_from_equity_securities", 5.10),
    ]
    cur.executemany(
        """
        INSERT INTO equity_revenue_breakdown (year, source, amount_billion)
        VALUES (?, ?, ?);
        """,
        rows,
    )


def _insert_investments(cur: sqlite3.Cursor):
    """Create a handful of investment entities and return a mapping of name→ID."""
    investments = [
        ("Private Equities Aggregate", "private_equity"),
        ("Public Equity Portfolio", "public_equity"),
        ("Corporate Debt Instruments", "debt"),
    ]
    cur.executemany(
        "INSERT INTO investments (name, investment_type) VALUES (?, ?);",
        investments,
    )
    # Build mapping (name -> id) to ease inserting gains
    cur.execute("SELECT investment_id, name FROM investments;")
    return {name: iid for iid, name in cur.fetchall()}


def _insert_investment_gains(cur: sqlite3.Cursor, id_map):
    """Populate yearly gain figures for each investment entity."""
    rows: List[Tuple[int, int, float]] = [
        # Private equities ----------------------------------------------------
        (id_map["Private Equities Aggregate"], 2017, 3.82),  # Relevant row
        (id_map["Private Equities Aggregate"], 2016, 2.17),
        (id_map["Private Equities Aggregate"], 2015, 3.29),
        # Public equities -----------------------------------------------------
        (id_map["Public Equity Portfolio"], 2017, 0.762),
        (id_map["Public Equity Portfolio"], 2016, 0.402),
        (id_map["Public Equity Portfolio"], 2015, 0.492),
        # Debt instruments (distractors) -------------------------------------
        (id_map["Corporate Debt Instruments"], 2017, 1.25),
        (id_map["Corporate Debt Instruments"], 2016, 0.98),
    ]
    cur.executemany(
        """
        INSERT INTO investment_gains (investment_id, year, gain_billion)
        VALUES (?, ?, ?);
        """,
        rows,
    )

###############################################################################
# Public generator                                                            #
###############################################################################

def create_augmented_database(db_path: str):
    """Generate the more complex synthetic finance database.

    The augmented version contains multiple related tables and extra rows that
    should not be required for the final answer but that increase the search
    space, forcing multi-hop reasoning.
    """

    # Ensure idempotency: wipe old DB if present
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # 1. Create schema
    _exec_script(cur, DDL_SCRIPT)

    # 2. Populate tables with data (both relevant and distractors)
    _insert_equity_revenue_rows(cur)
    id_map = _insert_investments(cur)
    _insert_investment_gains(cur, id_map)

    conn.commit()
    conn.close()

###############################################################################
# CLI wrapper                                                                 #
###############################################################################

def main():
    parser = argparse.ArgumentParser(
        description="Generate augmented synthetic finance DB for GS question"
    )
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the augmented SQLite DB will be stored",
    )
    args = parser.parse_args()

    create_augmented_database(args.output)


if __name__ == "__main__":
    main()
