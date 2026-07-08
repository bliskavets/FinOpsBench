import argparse
from pathlib import Path

from tools import list_all_plan_names, get_plan_shares_kt, sum_total_shares_kt


def find_401k_plan_name() -> str:
    """Search all available plan names and return the one that refers to the 401(k) plan.

    For robustness the search is executed in a case-insensitive manner and looks
    for the token "401" in the name (there is only one such plan in the DB).
    """
    for name in list_all_plan_names():
        if "401" in name.replace("(", "").replace(")", ""):  # crude normalisation
            return name  # we assume unique
    raise RuntimeError("Could not locate 401(k) plan in the database.")


def calculate_percentage(shares_kt: int, total_kt: int) -> str:
    """Return the percentage (one decimal) formatted with a trailing percent sign."""
    percentage = (shares_kt / total_kt) * 100
    return f"{round(percentage, 1)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the answer to the Vertex 401(k) stock percentage question.")
    parser.add_argument("--output", required=True, help="Path where the answer should be written.")
    args = parser.parse_args()

    # 1. Discover the exact plan name for the 401(k) reservation.
    plan_name = find_401k_plan_name()

    # 2. Retrieve shares for that plan and the grand total across plans.
    shares_kt = get_plan_shares_kt(plan_name)
    total_kt = sum_total_shares_kt()

    # 3. Compute the percentage.
    answer = calculate_percentage(shares_kt, total_kt)

    # 4. Persist the answer for the evaluation harness.
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
