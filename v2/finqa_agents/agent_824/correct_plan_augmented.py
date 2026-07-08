import argparse

from tools_augmented import (
    list_departments,
    sum_headcounts,
    calculate_percentage_growth,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # 1. Obtain the list of departments that were active during the period.
    #    According to the DB design, `active_only=True` filters on `is_active = 1`.
    departments = list_departments(active_only=True)

    # 2. Aggregate head-counts for each year across those departments.
    employees_1999 = sum_headcounts(departments, 1999)
    employees_2000 = sum_headcounts(departments, 2000)

    # 3. Compute the growth rate from 1999 → 2000 (percentage).
    growth_pct = calculate_percentage_growth(employees_1999, employees_2000)

    # 4. Format with one decimal place followed by '%' as in the report.
    answer = f"{growth_pct:.1f}%"

    # 5. Persist the answer for the evaluation harness.
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
