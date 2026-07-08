import argparse
from typing import List

# High-level tools that encapsulate DB access (augmented set)
from tools_augmented import (
    list_available_bp_shifts,
    get_scenario_id_for_shift,
    list_years_for_scenario,
    get_core_interest_increase_mil,
    calculate_average,
)


# ---------------------------------------------------------------------------
# Deterministic solver for the augmented environment
# ---------------------------------------------------------------------------

def build_solution() -> float:
    """Return the arithmetic mean (in millions) of the increase in annual
    interest cost produced by a 100-bp parallel shift for fiscal years 2011
    and 2010.

    Even though the augmented DB contains several scenarios (50, 100, 150 bp)
    and multiple fiscal years, only the consolidated figures for 2011 & 2010
    under the 100-bp scenario matter.  The steps below purposely traverse the
    tool chain so that an autonomous agent could reproduce the same path.
    """

    # 1. Discover that a 100-bp scenario exists.
    available_shifts: List[int] = list_available_bp_shifts()
    if 100 not in available_shifts:
        raise RuntimeError("Database does not contain the required 100-bp scenario.")

    # 2. Resolve the *scenario_id* corresponding to that magnitude.
    scenario_id: int = get_scenario_id_for_shift(100)

    # 3. Enumerate every fiscal year for which we have sensitivity data.
    years_all: List[int] = list_years_for_scenario(scenario_id)

    # 4. Restrict the calculation to exactly 2010 and 2011, ignoring noise.
    target_years = [year for year in years_all if year in (2010, 2011)]
    if len(target_years) != 2:
        raise RuntimeError("Expected both 2010 and 2011 to be present in sensitivity data.")

    # 5. Retrieve the consolidated cost-increase numbers for each target year.
    increases: List[float] = [
        get_core_interest_increase_mil(year, scenario_id) for year in target_years
    ]

    # 6. Compute and return the average.
    return calculate_average(increases)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the correct answer using the augmented tool set.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    average_mil: float = build_solution()

    # Present with one decimal place as required (e.g., 11.6)
    answer_str = f"{average_mil:.1f}"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
