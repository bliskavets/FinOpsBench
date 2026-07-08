import argparse
from tools import (
    list_available_years,
    get_rent_expense,
    compute_percentage_change,
    format_as_percentage,
)


def main():
    """Derive the percentage increase in rent expense from 2010 to 2011 using the
    public tools interface.  The steps intentionally rely on multiple tool
    invocations so that the reasoning path is non-trivial:

        1. Discover which fiscal years are available.
        2. Select the two consecutive years of interest (2010 → 2011).
        3. Retrieve each year’s rent expense.
        4. Compute the percentage change.
        5. Pretty-print the result.
    """

    parser = argparse.ArgumentParser(description="Compute YoY rent-expense increase (2010→2011)")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1️⃣  Discover the years for which we have data
    years_available = list_available_years()  # e.g., [2009, 2010, 2011]

    # 2️⃣  Ensure 2010 and 2011 exist in the dataset
    required_years = {2010, 2011}
    if not required_years.issubset(set(years_available)):
        raise ValueError("Required fiscal years 2010 and 2011 not present in the DB.")

    # 3️⃣  Fetch the rent expense for each year
    expense_2010 = get_rent_expense(2010)
    expense_2011 = get_rent_expense(2011)

    # 4️⃣  Compute the YoY percentage increase
    pct_increase = compute_percentage_change(expense_2010, expense_2011)

    # 5️⃣  Format as a percentage string with a single decimal place
    answer = format_as_percentage(pct_increase, decimals=1)

    # Persist the answer so the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
