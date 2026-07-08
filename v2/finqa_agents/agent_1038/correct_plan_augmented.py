import argparse
from tools_augmented import (
    list_all_plan_names,
    get_plan_id_by_name,
    list_years_with_expected_returns,
    get_expected_return_millions,
    calculate_percentage_change,
)


def _locate_relevant_plan() -> int:
    """Locate the *Foreign Pension* plan ID via a discovery hop.

    The augmented DB contains several plans.  The narrative of the scenario
    refers to the *foreign* pension plan (singular).  To make the logic
    resilient to potential name tweaks, we discover the plan by searching
    for a name that contains both substrings "Foreign" and "Pension".
    """
    for name in list_all_plan_names():
        if "foreign" in name.lower() and "pension" in name.lower():
            plan_id = get_plan_id_by_name(name)
            if plan_id is not None:
                return plan_id
    raise RuntimeError("Could not find the Foreign Pension plan in the database.")


def _fetch_expected_returns(plan_id: int, years=(2007, 2008)) -> dict:
    """Collect expected return figures for *years* for the specified *plan_id*."""
    available_years = set(list_years_with_expected_returns(plan_id))
    missing = [y for y in years if y not in available_years]
    if missing:
        raise ValueError(f"Expected return data missing for years: {missing}")

    return {y: get_expected_return_millions(plan_id, y) for y in years}


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan (augmented): compute percentage increase of expected return from 2007→2008 using the official toolset"
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    # 1️⃣ Identify the appropriate plan (one hop through discovery helpers)
    plan_id = _locate_relevant_plan()

    # 2️⃣ Retrieve the expected return figures for 2007 and 2008 (second hop)
    exp_returns = _fetch_expected_returns(plan_id, (2007, 2008))
    exp_2007 = exp_returns[2007]
    exp_2008 = exp_returns[2008]

    # 3️⃣ Compute the percentage change (final hop using generic helper)
    pct_change = calculate_percentage_change(exp_2007, exp_2008)
    pct_change_rounded = round(pct_change, 1)

    answer = f"{pct_change_rounded}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()