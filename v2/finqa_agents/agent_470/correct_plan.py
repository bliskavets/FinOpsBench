import argparse

from tools import _get_connection, compute_percent_change

COMPANY_NAME = "Illumina, Inc."
DB_PATH = "synthetic_finance.db"  # Default path where the DB is generated


def fetch_revenue_safe(company_name: str, fiscal_year: int) -> int:
    """A helper that safely retrieves revenue for a given fiscal year.

    It re-implements the SQL using an alias that does **not** collide with the
    SQLite keyword ``IS`` (which caused the previous failure).
    """
    query = (
        """
        SELECT ist.revenue
        FROM income_statements AS ist
        JOIN companies AS c ON c.id = ist.company_id
        WHERE c.name = ? AND ist.fiscal_year = ?
        """
    )
    with _get_connection(DB_PATH) as conn:
        cur = conn.execute(query, (company_name, fiscal_year))
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError(
                f"Revenue for {company_name} in fiscal year {fiscal_year} not found."
            )
        return int(row[0])


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan to compute revenue growth from 2005 to 2006."
    )
    parser.add_argument(
        "--output", required=True, help="File where the final answer will be written"
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step 1: Retrieve the two revenue figures from the database.
    # ---------------------------------------------------------------------
    revenue_2006 = fetch_revenue_safe(COMPANY_NAME, 2006)
    revenue_2005 = fetch_revenue_safe(COMPANY_NAME, 2005)

    # ---------------------------------------------------------------------
    # Step 2: Compute percent growth using the provided tool function.
    # ---------------------------------------------------------------------
    growth_pct = compute_percent_change(revenue_2006, revenue_2005, precision=1)

    answer = f"{growth_pct}%"  # e.g., "45.3%"

    # ---------------------------------------------------------------------
    # Step 3: Persist the answer so the evaluator can compare it.
    # ---------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
