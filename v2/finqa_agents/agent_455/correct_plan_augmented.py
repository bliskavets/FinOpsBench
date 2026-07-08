import argparse
from tools_augmented import (
    list_executives_with_salary_for_year,
    get_base_salary_for_executive_and_year,
)


def compute_salary_gap_for_year(year: int) -> int:
    """Return the gap between the largest and second-largest base salary for *year*."""

    # 1. List every executive that actually has a salary recorded for the given year.
    executives = list_executives_with_salary_for_year(year)
    if len(executives) < 2:
        raise ValueError("Need at least two salary records to compute a difference.")

    # 2. Retrieve each executive's base salary for that year via the authorised tool.
    salaries = []
    for name in executives:
        salary = get_base_salary_for_executive_and_year(name, year)
        salaries.append(salary)

    # 3. Identify the top two salaries.
    top_two = sorted(salaries, reverse=True)[:2]
    highest, second_highest = top_two

    # 4. Compute the numerical difference.
    return highest - second_highest


def main():
    parser = argparse.ArgumentParser(
        description="Compute the salary difference (highest − second-highest) for FY-2017 using only approved tools."
    )
    parser.add_argument("--output", required=True, help="Destination file for the final answer.")
    args = parser.parse_args()

    answer = compute_salary_gap_for_year(2017)

    # Persist the answer as plain text.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()