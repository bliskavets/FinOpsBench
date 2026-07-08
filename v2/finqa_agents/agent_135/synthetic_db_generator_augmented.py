import argparse
import sqlite3
from typing import Dict, List, Tuple

""" 
Augmented synthetic database generator for the transportation-and-construction / engineered-products task.
---------------------------------------------------------------------
Compared with the minimal version, this generator introduces several 
complicating factors intended to make the reasoning path longer:

1.  Third-party sales figures are no longer stored aggregated per year.
    Instead they are split into quarterly **transactions** that may be
    denominated in different currencies (USD or EUR).

2.  A separate **currency_rates** table provides USD conversion rates for
    every (currency, year) pair so that an agent has to convert before
    aggregating.

3.  Additional segments and many irrelevant transactions are inserted to
    create noise.

4.  The answer is still derivable:
      • The Engineered Products & Solutions (EPS) segment retains its
        narrative growth of +7 % for 2015→2016.
      • Transportation & Construction Solutions (TCS) raw transactions
        sum to 1 882 USD in 2015 and 1 802 USD in 2016 once converted,
        reproducing the original numbers the evaluation logic expects.
"""

###############################################################################
# Helper functions                                                             #
###############################################################################

def chunked_transactions(total_usd: float, usd_part: float, eur_rate: float) -> List[Tuple[int, str, float]]:
    """Return a list with two tuples: one USD, one EUR, that sum to total_usd.

    Each tuple: (quarter, currency_code, amount_in_currency).
    
    * ``usd_part`` is recorded in USD.
    * The remainder (total_usd - usd_part) is converted into EUR using the
      supplied ``eur_rate`` (USD per EUR) and stored as an EUR amount.
    """
    remainder_usd = round(total_usd - usd_part, 2)
    if remainder_usd < 0:
        raise ValueError("usd_part cannot exceed total_usd")

    eur_amount = round(remainder_usd / eur_rate, 2)  # recorded in EUR

    # Distribute across two arbitrary quarters for noise
    return [
        (1, "USD", round(usd_part / 2, 2)),  # Q1
        (2, "USD", round(usd_part / 2, 2)),  # Q2
        (3, "EUR", round(eur_amount / 2, 2)),  # Q3
        (4, "EUR", round(eur_amount / 2, 2)),  # Q4
    ]


def execute_many(con: sqlite3.Connection, sql: str, rows: List[Tuple]):
    cur = con.cursor()
    cur.executemany(sql, rows)
    con.commit()

###############################################################################
# DDL                                                                         #
###############################################################################

def create_schema(con: sqlite3.Connection):
    cur = con.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS segments (
            id   INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS narrative_growth (
            segment_id     INTEGER NOT NULL,
            year_from      INTEGER NOT NULL,
            year_to        INTEGER NOT NULL,
            metric         TEXT    NOT NULL DEFAULT 'third_party_sales',
            growth_percent REAL    NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(id)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS currencies (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS currency_rates (
            year           INTEGER NOT NULL,
            currency_code  TEXT    NOT NULL,
            usd_per_unit   REAL    NOT NULL,
            PRIMARY KEY (year, currency_code),
            FOREIGN KEY(currency_code) REFERENCES currencies(code)
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS sales_transactions (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            segment_id    INTEGER NOT NULL,
            year          INTEGER NOT NULL,
            quarter       INTEGER NOT NULL CHECK(quarter BETWEEN 1 AND 4),
            currency_code TEXT    NOT NULL,
            amount        REAL    NOT NULL,
            FOREIGN KEY(segment_id) REFERENCES segments(id),
            FOREIGN KEY(currency_code) REFERENCES currencies(code)
        );
        """
    )
    con.commit()

###############################################################################
# Data population                                                             #
###############################################################################

def populate_reference_data(con: sqlite3.Connection):
    # Segments of interest + distractors
    segments = [
        (1, "Engineered Products and Solutions"),
        (2, "Transportation and Construction Solutions"),
        (3, "Global Rolled Products"),  # noise
        (4, "Aluminum Extrusions"),      # noise
    ]
    execute_many(con, "INSERT OR IGNORE INTO segments(id, name) VALUES(?, ?)", segments)

    # Narrative growth — only the EPS 7 % figure we really need
    con.execute(
        """
        INSERT OR IGNORE INTO narrative_growth(segment_id, year_from, year_to, growth_percent)
        VALUES (1, 2015, 2016, 7.0)
        """
    )
    con.commit()

    # Currency reference data
    currencies = [("USD", "US Dollar"), ("EUR", "Euro")]
    execute_many(con, "INSERT OR IGNORE INTO currencies(code, name) VALUES(?, ?)", currencies)

    # Yearly average FX rates (USD per 1 unit of foreign currency)
    currency_rates = [
        (2015, "EUR", 1.10),
        (2016, "EUR", 1.11),
        (2015, "USD", 1.00),  # identity rates for completeness
        (2016, "USD", 1.00),
    ]
    execute_many(con, "INSERT OR REPLACE INTO currency_rates(year, currency_code, usd_per_unit) VALUES(?, ?, ?)", currency_rates)


def populate_sales_transactions(con: sqlite3.Connection):
    """Insert quarterly transactions for several segments.

    For TCS we craft data so that USD-converted totals equal:
        2015 → 1 882 USD
        2016 → 1 802 USD
    EPS transactions are *not* required to answer the question and are only
    inserted as distractors.
    """
    # === Transportation & Construction Solutions ===
    tcs_2015 = chunked_transactions(total_usd=1882.0, usd_part=1200.0, eur_rate=1.10)
    tcs_2016 = chunked_transactions(total_usd=1802.0, usd_part=1100.0, eur_rate=1.11)

    # Add segment_id & year to rows
    def attach(seg_id: int, year: int, rows: List[Tuple[int, str, float]]):
        return [(seg_id, year, q, cur, amt) for (q, cur, amt) in rows]

    sales_rows: List[Tuple[int, int, int, str, float]] = []
    sales_rows += attach(2, 2015, tcs_2015)
    sales_rows += attach(2, 2016, tcs_2016)

    # === EPS & other segments  — irrelevant noisy data ===
    # Random meaningless amounts (values picked arbitrarily)
    noise_data: Dict[int, List[Tuple[int, str, float]]] = {
        1: [(1, "USD", 300.0), (2, "USD", 310.0), (3, "USD", 320.0), (4, "USD", 330.0)],  # EPS 2015
        3: [(1, "USD", 800.0), (2, "EUR", 600.0)],  # GRP 2015
        4: [(1, "USD", 150.0), (2, "USD", 160.0)],  # Aluminum Extrusions 2016
    }

    for seg_id, rows in noise_data.items():
        year = 2015 if seg_id != 4 else 2016
        sales_rows += attach(seg_id, year, rows)

    execute_many(
        con,
        """
        INSERT INTO sales_transactions(segment_id, year, quarter, currency_code, amount)
        VALUES (?, ?, ?, ?, ?)
        """,
        sales_rows,
    )

###############################################################################
# Main CLI                                                                    #
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Generate augmented synthetic finance SQLite DB")
    parser.add_argument("--output", default="synthetic_finance.db", help="SQLite DB file to create")
    args = parser.parse_args()

    con = sqlite3.connect(args.output)
    try:
        create_schema(con)
        populate_reference_data(con)
        populate_sales_transactions(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
