import argparse
from tools_augmented import (
    get_company_id,
    list_divisions_for_company,
    get_division_staff_count,
    compute_sum,
    compute_percentage_change,
)


def aggregate_staff_for_year(company_name: str, year: int) -> int:
    """Return total staff count for *all* divisions of a company in a given year."""
    company_id = get_company_id(company_name)
    divisions = list_divisions_for_company(company_id)
    # Retrieve staff numbers division-by-division then sum them up.
    counts = [get_division_staff_count(div_id, year) for div_id, _ in divisions]
    return compute_sum(counts)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage change in Goldman Sachs staff numbers for 2013 vs 2012 using augmented tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    target_company = "Goldman Sachs"

    # 1. Aggregate total staff counts for each of the two years
    staff_2013 = aggregate_staff_for_year(target_company, 2013)
    staff_2012 = aggregate_staff_for_year(target_company, 2012)

    # 2. Calculate the YoY percentage change
    answer = compute_percentage_change(staff_2013, staff_2012)

    # 3. Persist the answer so that the evaluation framework can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
