import argparse
import sqlite3
from datetime import date
import random

# -----------------------------------------------------------------------------
# Synthetic *augmented* database generator
# -----------------------------------------------------------------------------
#   The basic version of the environment stored all information in a single
#   table.  This augmented generator splits the information across several
#   related tables (quarters → months → repurchase transactions) and also
#   introduces distracting data that are NOT required for the task.  An agent
#   must traverse the relational structure to collect the correct facts.
# -----------------------------------------------------------------------------

def _create_schema(cur: sqlite3.Cursor):
    """Create all tables needed for the augmented environment."""
    # Drop existing tables for idempotency
    cur.executescript(
        """
        DROP TABLE IF EXISTS repurchase_transactions;
        DROP TABLE IF EXISTS fiscal_months;
        DROP TABLE IF EXISTS fiscal_quarters;
        DROP TABLE IF EXISTS dividend_payments;       -- purely distracting
        """
    )

    # Core tables -------------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE fiscal_quarters (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            label       TEXT        NOT NULL,   -- e.g. "2016Q4"
            start_date  DATE        NOT NULL,
            end_date    DATE        NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE fiscal_months (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            quarter_id  INTEGER     NOT NULL REFERENCES fiscal_quarters(id),
            label       TEXT        NOT NULL,
            start_date  DATE        NOT NULL,
            end_date    DATE        NOT NULL
        );
        """
    )

    cur.execute(
        """
        CREATE TABLE repurchase_transactions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            month_id    INTEGER     NOT NULL REFERENCES fiscal_months(id),
            shares      INTEGER     NOT NULL,
            price_paid  REAL,
            program_flg INTEGER     DEFAULT 1  -- 1 if under program, 0 otherwise
        );
        """
    )

    # A red-herring table ------------------------------------------------------
    cur.execute(
        """
        CREATE TABLE dividend_payments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            record_date DATE NOT NULL,
            payment_date DATE NOT NULL,
            cash_amount  REAL NOT NULL
        );
        """
    )


def _insert_core_data(cur: sqlite3.Cursor):
    """Populate the tables with rows needed to answer the task plus noise."""
    # -------- Quarter that ends 2016-12-31 (THE ONE THAT MATTERS) ------------
    cur.execute(
        """INSERT INTO fiscal_quarters(label, start_date, end_date)
            VALUES (?,?,?)""",
        ("2016Q4", "2016-09-26", "2016-12-31"),
    )
    q4_2016_id = cur.lastrowid

    # Three fiscal months inside the quarter
    months_info = [
        # label, start, end, total_shares
        ("2016-09-26→2016-10-30", "2016-09-26", "2016-10-30", 1_294_018),
        ("2016-10-31→2016-11-27", "2016-10-31", "2016-11-27", 712_100),
        ("2016-11-28→2016-12-31", "2016-11-28", "2016-12-31", 1_281_651),
    ]

    month_ids = []
    for label, start_d, end_d, total in months_info:
        cur.execute(
            """INSERT INTO fiscal_months(quarter_id, label, start_date, end_date)
                VALUES (?,?,?,?)""",
            (q4_2016_id, label, start_d, end_d),
        )
        month_id = cur.lastrowid
        month_ids.append((month_id, total))

    # Break each monthly total into 3-5 individual transactions of random size
    random.seed(42)  # make deterministic for reproducibility
    for m_id, monthly_total in month_ids:
        remaining = monthly_total
        tx_chunks = []
        # Decide how many chunks (3–5)
        n_chunks = random.randint(3, 5)
        for i in range(n_chunks - 1):
            # ensure each chunk has at least 5k shares but leave enough for later
            max_share = remaining - (n_chunks - i - 1) * 5_000
            chunk = random.randint(5_000, max_share)
            tx_chunks.append(chunk)
            remaining -= chunk
        tx_chunks.append(remaining)  # last chunk ensures exact total

        # Insert chunks as separate transactions
        for chunk in tx_chunks:
            price = round(random.uniform(220.0, 270.0), 2)
            cur.execute(
                """INSERT INTO repurchase_transactions (month_id, shares, price_paid)
                    VALUES (?,?,?)""",
                (m_id, chunk, price),
            )

    # -------------- NOISE: another quarter with meaningless data --------------
    cur.execute(
        """INSERT INTO fiscal_quarters(label, start_date, end_date)
            VALUES (?,?,?)""",
        ("2017Q1", "2017-01-01", "2017-04-02"),
    )
    q1_2017_id = cur.lastrowid

    other_months = [
        ("2017-01", "2017-01-01", "2017-01-29", 350_000),
        ("2017-02", "2017-01-30", "2017-02-26", 275_000),
        ("2017-03", "2017-02-27", "2017-04-02", 500_000),
    ]
    for label, start_d, end_d, total in other_months:
        cur.execute(
            """INSERT INTO fiscal_months(quarter_id, label, start_date, end_date)
                VALUES (?,?,?,?)""",
            (q1_2017_id, label, start_d, end_d),
        )
        m_id = cur.lastrowid
        # Insert a single dummy transaction per month
        cur.execute(
            """INSERT INTO repurchase_transactions(month_id, shares, price_paid)
                VALUES (?,?,?)""",
            (m_id, total, 250.00),
        )

    # --------------------- NOISE: dividend payments table ---------------------
    dividend_rows = [
        ("2016-11-15", "2016-12-05", 250_000_000.00),
        ("2017-02-15", "2017-03-05", 255_000_000.00),
    ]
    cur.executemany(
        """INSERT INTO dividend_payments(record_date, payment_date, cash_amount)
            VALUES (?,?,?)""",
        dividend_rows,
    )


def create_augmented_db(db_path: str):
    """Create the augmented synthetic finance database in *db_path*."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    _create_schema(cur)
    _insert_core_data(cur)

    conn.commit()
    conn.close()


# -----------------------------------------------------------------------------
# Entry-point
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Generate the augmented synthetic SQLite database for the share-repurchase scenario.")
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database will be saved.",
    )
    args = parser.parse_args()

    create_augmented_db(args.output)


if __name__ == "__main__":
    main()
