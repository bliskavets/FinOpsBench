import argparse
from typing import List

# Import the abstractions ("tools") that the agent will be given.
import tools

# ---------------------------------------------------------------------------
# Correct plan implementation (non-agentic)
# ---------------------------------------------------------------------------
# The business question is:
#     "What was the average cash flow from 2010 to 2012?"
#
# A human (or an agent) who only has access to the tools would follow roughly
# these steps:
#   1. Determine which fiscal years fall in the requested range → 2010, 2011,
#      2012.  (We demonstrate the use of list_available_cash_flow_years() even
#      though the range is known from the question — it exercises one extra
#      hop.)
#   2. For each of those years, call get_cash_flow_for_year(year) to obtain the
#      figure (in millions of U.S. dollars).
#   3. Call compute_average(values) to obtain the arithmetic mean.
#   4. Format the answer as an integer, because the underlying numbers are all
#      whole-million amounts and their mean is an integer (920).
#
# The script below follows exactly that plan.


def gather_cash_flows(years: List[int]) -> List[float]:
    """Helper that retrieves cash-flow numbers for the given list of years."""
    flows = []
    for y in years:
        flows.append(tools.get_cash_flow_for_year(y))
    return flows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    # 1. Identify the relevant fiscal years that exist in the database.
    available_years = tools.list_available_cash_flow_years()
    years_of_interest = [y for y in available_years if 2010 <= y <= 2012]
    if not years_of_interest:
        raise RuntimeError("No data found for years 2010-2012.")

    # 2. Retrieve the cash-flow numbers for those years.
    cash_flows = gather_cash_flows(years_of_interest)

    # 3. Compute the average using the provided helper tool.
    average_value = tools.compute_average(cash_flows)

    # 4. Format → the expected answer is an integer string ("920").
    answer = str(int(round(average_value)))

    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()