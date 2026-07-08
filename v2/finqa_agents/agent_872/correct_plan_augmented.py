import argparse
from tools_augmented import (
    find_company_id,
    list_statement_ids,
    get_statement_version,
    get_statement_value,
    get_adjustment_amount_by_keyword,
)


def compute_adjusted_net_revenue(
    company_keyword: str = "Entergy Wholesale Commodities", year: int = 2016
) -> int:
    """Compute what *net revenue* would have been in *year* for the company
    whose name matches *company_keyword* **excluding** the FitzPatrick
    reimbursement agreement gain.
    """

    # ------------------------------------------------------------------
    # 1. Locate the company in the DB
    # ------------------------------------------------------------------
    company_id = find_company_id(company_keyword)
    if company_id is None:
        raise ValueError(f"Company containing '{company_keyword}' not found in DB.")

    # ------------------------------------------------------------------
    # 2. Fetch all net-revenue statements for the required year and pick the
    #    officially *reported* one (ignore pro-forma or other versions).
    # ------------------------------------------------------------------
    candidate_stmt_ids = list_statement_ids(company_id, year, "net_revenue")
    reported_stmt_id = None
    for sid in candidate_stmt_ids:
        if get_statement_version(sid) == "reported":
            reported_stmt_id = sid
            break

    if reported_stmt_id is None:
        raise ValueError("Reported net-revenue statement for the given year not found.")

    # ------------------------------------------------------------------
    # 3. Retrieve the reported value and the FitzPatrick reimbursement amount
    # ------------------------------------------------------------------
    reported_value = get_statement_value(reported_stmt_id)
    fitz_gain = get_adjustment_amount_by_keyword(
        reported_stmt_id, "FitzPatrick reimbursement"
    )
    if fitz_gain is None:
        raise ValueError("FitzPatrick reimbursement adjustment not located.")

    # ------------------------------------------------------------------
    # 4. Compute the hypothetical value without the gain
    # ------------------------------------------------------------------
    return reported_value - fitz_gain


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute 2016 net revenue without FitzPatrick reimbursement gain."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    adjusted_net_rev = compute_adjusted_net_revenue()

    with open(args.output, "w") as f:
        f.write(str(adjusted_net_rev))


if __name__ == "__main__":
    main()
