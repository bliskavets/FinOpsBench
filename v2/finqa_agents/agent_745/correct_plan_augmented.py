import argparse
from tools_augmented import (
    list_available_years_for_category,
    get_yearly_revenue,
    compute_average,
)

CATEGORY = "foreign exchange"
TARGET_YEARS = {2012, 2013}

def main() -> str:
    """Compute the average foreign-exchange income for 2012 & 2013."""
    # 1. Discover which fiscal years exist for the chosen revenue category.
    available_years = set(list_available_years_for_category(CATEGORY))

    # 2. Identify the two years of interest.
    relevant_years = sorted(available_years.intersection(TARGET_YEARS))
    if len(relevant_years) != 2:
        raise ValueError("Database does not contain both 2012 and 2013 data for foreign exchange.")

    # 3. Retrieve the yearly revenue figures.
    revenues = []
    for yr in relevant_years:
        amount = get_yearly_revenue(CATEGORY, yr)
        if amount is None:
            raise ValueError(f"Missing revenue data for {CATEGORY} in {yr}.")
        revenues.append(amount)

    # 4. Compute the arithmetic mean.
    avg_revenue = compute_average(revenues)

    # 5. Round to nearest whole number (figures are already in millions) and return.
    return str(int(round(avg_revenue)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan (augmented) to compute average FX income.")
    parser.add_argument("--output", required=True, help="Path to file where the computed answer will be written.")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)
