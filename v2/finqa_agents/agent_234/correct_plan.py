import argparse
import re
from tools import list_all_assumption_changes, get_pension_expense_impact


def pick_assumption(pattern: str, candidates):
    """Return the first candidate matching the regex pattern (case-insensitive)."""
    regex = re.compile(pattern, re.IGNORECASE)
    for c in candidates:
        if regex.search(c):
            return c
    return None


def solve_question():
    # 1. Discover which assumption change strings exist
    assumptions = list_all_assumption_changes()

    # 2. Identify the two specific assumption changes we care about
    disc_assumption = pick_assumption(r"decrease .*discount rate", assumptions)
    return_assumption = pick_assumption(r"decrease .*expected long\s*-?term return", assumptions)

    if disc_assumption is None or return_assumption is None:
        raise ValueError("Required assumptions not found in database via tools.")

    # 3. Fetch their respective impacts
    disc_impact = get_pension_expense_impact(disc_assumption)
    return_impact = get_pension_expense_impact(return_assumption)

    if disc_impact is None or return_impact is None:
        raise ValueError("Unable to retrieve impact values for assumptions.")

    # 4. Compare and formulate answer
    answer = "yes" if disc_impact > return_impact else "no"
    return answer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    answer = solve_question()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()