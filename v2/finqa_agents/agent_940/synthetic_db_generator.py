import argparse
import sqlite3

# ---------------------------------------------------------------------------
# Synthetic database generator for the equity-plan scenario (step 2)
# ---------------------------------------------------------------------------
# We only model the minimal data needed to answer the question:
#   "What portion of the securities approved by the security holders is issued?"
#
# A single table `equity_plans` is enough at this stage.  It contains one row
# for the category "equity compensation plans approved by security holders".
# ---------------------------------------------------------------------------

def create_schema(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS equity_plans (
            plan_category TEXT PRIMARY KEY,
            securities_to_be_issued INTEGER NOT NULL,
            weighted_avg_exercise_price REAL NOT NULL,
            securities_remaining INTEGER NOT NULL
        );
        """
    )
    conn.commit()


def populate_data(conn: sqlite3.Connection):
    cur = conn.cursor()
    # Clear existing data if any (idempotent generator)
    cur.execute("DELETE FROM equity_plans;")

    # Insert the canonical row from the scenario.
    cur.execute(
        """
        INSERT INTO equity_plans (
            plan_category,
            securities_to_be_issued,
            weighted_avg_exercise_price,
            securities_remaining
        ) VALUES (?, ?, ?, ?);
        """,
        (
            "equity compensation plans approved by security holders",
            1_471_449,   # issued upon exercise of outstanding options/warrants/rights
            136.62,      # weighted-average exercise price (not used in calculation)
            3_578_241,   # remaining available for future issuance
        ),
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="synthetic_finance.db",
        help="Path where the SQLite database should be written.",
    )
    args = parser.parse_args()

    # Create (or overwrite) the SQLite file
    conn = sqlite3.connect(args.output)

    try:
        create_schema(conn)
        populate_data(conn)
        print(f"Synthetic finance database generated at {args.output}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
