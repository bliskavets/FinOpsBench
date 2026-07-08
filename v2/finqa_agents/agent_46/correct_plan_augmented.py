import argparse
from pathlib import Path

from tools_augmented import (
    list_available_compensation_plans,
    get_internal_plan_identifier,
    get_fiscal_year_identifier,
    get_fiscal_quarter_identifier,
    fetch_units_granted,
    compute_integer_average,
)


###############################################################################
#  correct_plan_augmented.py                                                  #
#                                                                             #
#  This script reproduces, step-by-step, a *human-crafted* chain of reasoning  #
#  that uses ONLY the public API exported by ``tools_augmented.py`` to obtain  #
#  the answer to the target finance question:                                 #
#                                                                             #
#      "What was the average shares granted as part of the long-term          #
#       incentive plan, in the first quarter of 2012, 2011 and 2010?"         #
#                                                                             #
#  The script is intentionally explicit about each informational hop so that  #
#  automated evaluation can verify a feasible path exists for an agent model. #
###############################################################################


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to the output file for the answer."
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step 1 – Discover *all* compensation plans so we can locate the one
    #          relevant to the question.  Although we already know the plan
    #          name, doing it this way mimics how an autonomous agent might
    #          proceed using the available tooling.
    # ---------------------------------------------------------------------
    available_plans = list_available_compensation_plans()
    target_plan_name = "Long-Term Incentive Plan"
    if target_plan_name not in available_plans:
        raise RuntimeError(
            f"Expected plan '{target_plan_name}' not found in list_available_compensation_plans()"
        )

    # ---------------------------------------------------------------------
    # Step 2 – Translate the human-readable plan name into the internal
    #          *plan_id* used by the database.
    # ---------------------------------------------------------------------
    plan_id = get_internal_plan_identifier(target_plan_name)

    # ---------------------------------------------------------------------
    # Step 3 – For each year of interest (2010–2012), resolve the internal
    #          *year_id* and the *quarter_id* for Q1.
    # ---------------------------------------------------------------------
    years_of_interest = [2010, 2011, 2012]
    q1_id = get_fiscal_quarter_identifier(1)  # Quarter 1 is constant

    # Collect the granted units for each year.
    units_list = []
    for year in years_of_interest:
        year_id = get_fiscal_year_identifier(year)
        units = fetch_units_granted(plan_id, year_id, q1_id)
        units_list.append(units)

    # ---------------------------------------------------------------------
    # Step 4 – Compute the integer average of the three annual grant numbers.
    # ---------------------------------------------------------------------
    average_units = compute_integer_average(units_list)

    # ---------------------------------------------------------------------
    # Step 5 – Persist the answer.
    # ---------------------------------------------------------------------
    Path(args.output).write_text(str(average_units), encoding="utf-8")


if __name__ == "__main__":
    main()
