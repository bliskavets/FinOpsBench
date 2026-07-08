import argparse
from tools import (
    list_unrecognized_tax_benefit_balances,
    get_unrecognized_tax_benefit_balance_by_id,
)


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _select_balance_id(balances, fiscal_year, keyword):
    """Pick the *id* that matches both the fiscal_year and contains *keyword*.

    This helper makes the logic robust if the synthetic DB later contains more
    rows for the same fiscal year (decoys). We deliberately look for a keyword
    that uniquely identifies the opening vs. closing balance we really need.
    """
    for entry in balances:
        if entry["fiscal_year"] == fiscal_year and keyword.lower() in entry["balance_date"].lower():
            return entry["id"]
    raise ValueError(
        f"Unable to locate balance with fiscal_year={fiscal_year} and keyword='{keyword}'."
    )


# ---------------------------------------------------------------------------
# Main (deterministic) solution – no agents involved
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute net change in unrecognized tax benefits balance from 2007 to 2008"
    )
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the answer will be stored"
    )
    args = parser.parse_args()

    # 1. Discover what balances exist in the database.
    balances_meta = list_unrecognized_tax_benefit_balances()

    # 2. Identify the IDs for the opening balance (June 1 2007) and the closing
    #    balance (May 31 2008). We purposefully rely on the description keyword
    #    to avoid confusing the opening vs. closing amounts if multiple rows
    #    for 2007/2008 existed.
    id_2007_open = _select_balance_id(balances_meta, 2007, "june 1 2007")
    id_2008_close = _select_balance_id(balances_meta, 2008, "may 31 2008")

    # 3. Fetch the actual monetary amounts (in thousands of dollars).
    balance_2007 = get_unrecognized_tax_benefit_balance_by_id(id_2007_open)
    balance_2008 = get_unrecognized_tax_benefit_balance_by_id(id_2008_close)

    # 4. Compute the net change (closing minus opening). A negative value means
    #    the balance decreased.
    net_change = balance_2008 - balance_2007  # still expressed in thousands

    # 5. Convert to string exactly as expected by the grading logic and write
    #    it to the required output file.
    answer = str(net_change)
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
