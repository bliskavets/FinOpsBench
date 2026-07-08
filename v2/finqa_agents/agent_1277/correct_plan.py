import argparse
from tools import (
    list_years_for_category,
    get_deductions_amount,
    compute_difference,
)

def main(output_path: str):
    # 1. Discover which years have deduction data.
    deduction_years = list_years_for_category("deductions")
    if not deduction_years:
        raise ValueError("No deduction data available in the database.")

    # 2. Identify the two most recent consecutive years up to and including 2007.
    #    This keeps the logic generic: if more years were added later, the code
    #    would still pick 2007 and the immediately-preceding year.
    if 2007 not in deduction_years:
        raise ValueError("Expected year 2007 not found in the deduction data.")

    deduction_years.sort()  # ensure ascending order
    idx_2007 = deduction_years.index(2007)
    if idx_2007 == 0:
        raise ValueError("Year 2007 has no earlier year to compare against.")

    year_prev = deduction_years[idx_2007 - 1]

    # 3. Fetch the amounts for the two years via the dedicated tool.
    amount_2007 = get_deductions_amount(2007)
    amount_prev = get_deductions_amount(year_prev)

    # 4. Compute the increase using the helper tool.
    increase = compute_difference(amount_2007, amount_prev)

    # 5. Persist the answer as plain string.
    with open(output_path, "w") as f:
        f.write(str(increase))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()
    main(args.output)