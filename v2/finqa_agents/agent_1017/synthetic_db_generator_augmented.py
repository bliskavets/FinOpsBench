import argparse
import sqlite3
import os
from typing import List, Tuple, Optional

"""
Augmented synthetic database generator for the ICOS-acquisition scenario.

The augmented version introduces a richer schema and several distractor rows to
make the reasoning path longer while still keeping the information necessary to
answer the question reachable.

Fixes relative to the previous (buggy) version:
  • Replaces the undefined identifier ``NULL`` with Python's ``None`` when
    inserting NULLs into SQLite columns.
  • Adds PRAGMA foreign_keys = ON to enforce FK constraints during generation.
  • Minor type-hints / clean-up for readability.
"""

###############################################################################
# Helper functions                                                             #
###############################################################################


def _val(acq_id: int, item_id: int, amount: float, *,
         source: str = "purchase-price allocation",
         date: str = "2007-01-29") -> Tuple[int, int, str, float, str, str]:
    """Return a tuple shaped for ``acquisition_valuation_items`` executemany."""
    return acq_id, item_id, "USD", amount, source, date


###############################################################################
# Core generation logic                                                        #
###############################################################################

def build_database(db_path: str) -> None:
    # Re-create file from scratch for idempotency
    if os.path.exists(db_path):
        os.remove(db_path)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    # ---------------------------------------------------------------------
    # 1. Schema definition
    # ---------------------------------------------------------------------
    cur.executescript(
        """
        CREATE TABLE companies (
            id      INTEGER PRIMARY KEY,
            name    TEXT UNIQUE NOT NULL
        );

        CREATE TABLE acquisitions (
            id                  INTEGER PRIMARY KEY,
            acquirer_company_id INTEGER NOT NULL,
            target_company_id   INTEGER NOT NULL,
            announcement_date   TEXT NOT NULL,
            close_date          TEXT,
            code                TEXT UNIQUE,
            FOREIGN KEY(acquirer_company_id) REFERENCES companies(id),
            FOREIGN KEY(target_company_id)   REFERENCES companies(id)
        );

        CREATE TABLE valuation_items_lookup (
            id        INTEGER PRIMARY KEY,
            item_name TEXT UNIQUE NOT NULL,
            category  TEXT
        );

        CREATE TABLE acquisition_valuation_items (
            id             INTEGER PRIMARY KEY,
            acquisition_id INTEGER NOT NULL,
            item_id        INTEGER NOT NULL,
            currency       TEXT DEFAULT 'USD',
            fair_value     REAL NOT NULL,
            source         TEXT,
            as_of_date     TEXT,
            FOREIGN KEY(acquisition_id) REFERENCES acquisitions(id),
            FOREIGN KEY(item_id)        REFERENCES valuation_items_lookup(id)
        );

        -- Noise table, not used by the main plan
        CREATE TABLE currencies (
            code      TEXT PRIMARY KEY,
            full_name TEXT
        );
        """
    )

    # ------------------------------------------------------------------
    # 2. Static data inserts
    # ------------------------------------------------------------------
    companies: List[Tuple[int, str]] = [
        (1, "Eli Lilly and Company"),
        (2, "ICOS Corporation"),
        (3, "Hypnion, Inc."),
        (4, "Ivy Animal Health, Inc."),
        (5, "TransPharma Medical Ltd."),
        (6, "Dummy Distractor Corp."),
    ]
    cur.executemany("INSERT INTO companies (id, name) VALUES (?, ?);", companies)

    item_names: List[Tuple[int, str, str]] = [
        (1, "cash and short-term investments", "working capital"),
        (2, "developed product technology (cialis)", "intangible assets"),
        (3, "tax benefit of net operating losses", "taxes"),
        (4, "goodwill", "intangible assets"),
        (5, "total purchase price", "summary metric"),
        (6, "acquired in-process research and development", "R&D"),
        (7, "long-term debt assumed", "liabilities"),
        (8, "deferred taxes", "taxes"),
        (9, "other assets and liabilities net", "working capital"),
    ]
    cur.executemany(
        "INSERT INTO valuation_items_lookup (id, item_name, category) VALUES (?, ?, ?);",
        item_names,
    )

    cur.executemany(
        "INSERT INTO currencies (code, full_name) VALUES (?, ?);",
        [("USD", "United States Dollar"), ("EUR", "Euro"), ("GBP", "British Pound")],
    )

    # ------------------------------------------------------------------
    # 3. Acquisition rows (id, acquirer, target, announce, close, code)
    # ------------------------------------------------------------------
    acquisitions: List[Tuple[int, int, int, str, Optional[str], str]] = [
        (1, 1, 2, "2006-10-17", "2007-01-29", "LLY-ICOS"),
        (2, 1, 3, "2007-03-20", "2007-04-02", "LLY-HYPN"),
        (3, 1, 4, "2007-04-05", "2007-06-01", "LLY-IVY"),
        (4, 1, 5, "2008-06-15", None,            "LLY-TPMD"),  # <<< fixed NULL → None
        (5, 6, 3, "2007-07-07", "2007-08-08", "DISTRACTOR-1"),
    ]
    cur.executemany(
        """
        INSERT INTO acquisitions (
            id, acquirer_company_id, target_company_id, announcement_date, close_date, code
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        acquisitions,
    )

    # ------------------------------------------------------------------
    # 4. Valuation items per acquisition (values in USD millions)
    # ------------------------------------------------------------------
    valuation_rows: List[Tuple[int, int, str, float, str, str]] = []

    # LLY-ICOS (target acquisition) — acquisition_id = 1
    valuation_rows.extend([
        _val(1, 1, 197.7),   # cash
        _val(1, 2, 1659.9),  # developed tech
        _val(1, 3, 404.1),   # NOL tax benefit  (numerator)
        _val(1, 4, 646.7),   # goodwill
        _val(1, 7, -275.6),  # debt
        _val(1, 8, -583.5),  # deferred taxes
        _val(1, 9, -32.1),   # other assets/liab
        _val(1, 6, 303.5),   # IPR&D
        _val(1, 5, 2320.7),  # total purchase price (denominator)
    ])

    # LLY-HYPN (id = 2) — distractor
    valuation_rows.extend([
        _val(2, 6, 291.1, date="2007-04-02"),
        _val(2, 5, 445.0, date="2007-04-02"),
    ])

    # LLY-IVY (id = 3) — distractor
    valuation_rows.extend([
        _val(3, 4, 25.0, date="2007-06-01"),
        _val(3, 6, 37.0, date="2007-06-01"),
        _val(3, 5, 445.0, date="2007-06-01"),
    ])

    # LLY-TPMD (id = 4) — mostly noise (no purchase price recorded)
    valuation_rows.append(_val(4, 6, 120.0, date="2008-06-15"))

    # DISTRACTOR-1 (id = 5)
    valuation_rows.extend([
        _val(5, 3, 123.4, date="2007-08-08"),  # looks similar but wrong acquisition
        _val(5, 5, 999.9, date="2007-08-08"),
    ])

    cur.executemany(
        """
        INSERT INTO acquisition_valuation_items (
            acquisition_id, item_id, currency, fair_value, source, as_of_date
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        valuation_rows,
    )

    conn.commit()
    conn.close()


###############################################################################
# CLI                                                                        #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the augmented synthetic finance database.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="SQLite database path (default: synthetic_finance.db)",
    )
    args = parser.parse_args()

    build_database(args.output)


if __name__ == "__main__":
    main()
