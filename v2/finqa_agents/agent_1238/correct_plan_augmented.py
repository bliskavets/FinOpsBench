import argparse

# Tools from the augmented toolkit -------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_fiscal_year_id,
    get_debt_item_id,
    get_debt_amount,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Deterministic plan for the augmented environment                             
# ---------------------------------------------------------------------------
# Question to answer (same as basic version):
#   "what is the value of current maturities of long-term debt as a percent
#    of total long-term debt for the first column?"
#
# The augmented database spreads information across multiple tables.  The
# shortest reliable route involves the following steps (each is a separate
# TOOL call):
#   1. Resolve the company name "Kinder Morgan"  -> company_id
#   2. Resolve the fiscal year 2013              -> fiscal_year_id
#   3. Fetch debt_item_id for   "current maturities of long-term debt"
#   4. Fetch amount (column-1) for that debt_item_id                      (numerator)
#   5. Fetch debt_item_id for   "total long-term debt 2013 kmp"
#   6. Fetch amount (column-1) for that debt_item_id                      (denominator)
#   7. Compute percentage via the generic helper.
#
# This yields a 7-hop trajectory that the agent will later have to discover.
# ---------------------------------------------------------------------------

def run_plan() -> str:
    """Execute the canonical series of tool calls that produces the answer."""
    # Hop 1 & 2 – identify company and fiscal year entities
    company_id = get_company_id("Kinder Morgan")           # Hop 1
    fiscal_year_id = get_fiscal_year_id(2013)               # Hop 2

    # Hop 3 & 4 – obtain numerator (current maturities)
    curr_mat_item_id = get_debt_item_id(
        company_id, fiscal_year_id, "current maturities of long-term debt"
    )                                                       # Hop 3
    curr_mat_amount = get_debt_amount(curr_mat_item_id, column_index=1)  # Hop 4

    # Hop 5 & 6 – obtain denominator (total long-term debt)
    ttl_debt_item_id = get_debt_item_id(
        company_id, fiscal_year_id, "total long-term debt 2013 kmp"
    )                                                       # Hop 5
    ttl_debt_amount = get_debt_amount(ttl_debt_item_id, column_index=1)  # Hop 6

    # Hop 7 – percentage calculation + formatting
    answer = calculate_percentage(curr_mat_amount, ttl_debt_amount)      # Hop 7
    return answer


def main():
    parser = argparse.ArgumentParser(description="Solve finance Q using augmented tools")
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    final_answer = run_plan()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(final_answer)


if __name__ == "__main__":
    main()
