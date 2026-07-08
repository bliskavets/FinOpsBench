import argparse
import re
from tools_augmented import (
    get_scenario_name_by_year,
    list_assumptions_for_scenario,
    get_impact_on_pension_expense,
)


def _pick(pattern: str, options):
    """Return first item in *options* that matches regex *pattern* (case-insensitive)."""
    regex = re.compile(pattern, re.IGNORECASE)
    for opt in options:
        if regex.search(opt):
            return opt
    return None


def solve():
    # 1. Identify the scenario that corresponds to year 2008
    scenario_name = get_scenario_name_by_year(2008)
    if scenario_name is None:
        raise ValueError("Scenario for year 2008 not found in database.")

    # 2. Retrieve all assumption descriptions for that scenario
    assumptions = list_assumptions_for_scenario(scenario_name)
    if not assumptions:
        raise ValueError("No assumptions registered for scenario '2008'.")

    # 3. Select the two assumptions we care about via regex matching
    discount_assump = _pick(r"decrease .*discount rate", assumptions)
    return_assump = _pick(r"decrease .*expected long\s*-?term return", assumptions)

    if discount_assump is None or return_assump is None:
        raise ValueError("Required assumption descriptions not found.")

    # 4. Fetch their impact values
    discount_impact = get_impact_on_pension_expense(scenario_name, discount_assump)
    return_impact = get_impact_on_pension_expense(scenario_name, return_assump)

    if discount_impact is None or return_impact is None:
        raise ValueError("Impact values missing for one or both assumptions.")

    # 5. Compare and craft final yes/no answer
    answer = "yes" if discount_impact > return_impact else "no"
    return answer


def main():
    parser = argparse.ArgumentParser(description="Solve the pension-expense comparison using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the answer string to")
    args = parser.parse_args()

    result = solve()

    with open(args.output, "w") as f:
        f.write(result)


if __name__ == "__main__":
    main()