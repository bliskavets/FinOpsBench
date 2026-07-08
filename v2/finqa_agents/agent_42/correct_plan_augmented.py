import argparse

from tools_augmented import (
    get_company_id,
    get_component_id,
    get_component_revenue,
    get_total_revenue,
    compute_percentage,
)

"""correct_plan_augmented.py

Derives the answer to the question:
    "in 2003 what was the percent of the total revenues from vies?"

This augmented version obeys the more granular database schema where the
information is scattered across several tables.  The sequence of steps
mirrors what an autonomous agent would need to discover:

    1. Resolve the *company identifier* for "JPMorgan Chase & Co.".
    2. Resolve the *component identifier* for the revenue line
       "Variable-Interest Entities (VIEs)".
    3. Retrieve the 2003 revenue of that component.
    4. Retrieve the firm's 2003 *total* revenue.
    5. Compute the percentage share and persist the result.
"""


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute JPMorgan Chase VIE revenue share for 2003 (augmented DB)."
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path of the file that will receive the answer",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 🛈  Step 1: identify the company of interest
    # ------------------------------------------------------------------
    company_name = "JPMorgan Chase & Co."
    company_id = get_company_id(company_name)

    # ------------------------------------------------------------------
    # 🛈  Step 2: identify the revenue component representing VIEs
    # ------------------------------------------------------------------
    component_name = "Variable-Interest Entities (VIEs)"
    component_id = get_component_id(component_name)

    # ------------------------------------------------------------------
    # 🛈  Step 3: gather atomic numeric facts via specialised tools
    # ------------------------------------------------------------------
    year = 2003
    vie_revenue = get_component_revenue(company_id, component_id, year)
    total_revenue = get_total_revenue(company_id, year)

    # ------------------------------------------------------------------
    # 🛈  Step 4: compute the required share with stable formatting
    # ------------------------------------------------------------------
    answer = compute_percentage(vie_revenue, total_revenue, decimals=1)

    # ------------------------------------------------------------------
    # 🛈  Step 5: emit the final answer
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
