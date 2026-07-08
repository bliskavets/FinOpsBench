import argparse
from tools import list_available_years_for_category, get_trading_revenue, compute_average

CATEGORY = "foreign exchange"
TARGET_YEARS = {2012, 2013}

def main() -> str:
    """Derive the answer using only the public tools interface."""
    # 1. Discover which years exist for the chosen category
    available_years = set(list_available_years_for_category(CATEGORY))

    # 2. Intersect with the years we care about (2012 & 2013)
    relevant_years = sorted(available_years.intersection(TARGET_YEARS))
    if len(relevant_years) != 2:
        raise ValueError("Database does not contain both 2012 and 2013 data for foreign exchange.")

    # 3. Fetch the revenue figures for each year
    revenues = []
    for yr in relevant_years:
        amount = get_trading_revenue(CATEGORY, yr)
        if amount is None:
            raise ValueError(f"Missing revenue data for {CATEGORY} in {yr}.")
        revenues.append(amount)

    # 4. Compute the average using the helper tool
    avg_revenue = compute_average(revenues)

    # 5. Round to the nearest integer (the figures are in millions) and return as string
    return str(int(round(avg_revenue)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan to compute average FX income for 2012 & 2013.")
    parser.add_argument("--output", required=True, help="Path to file where the computed answer will be written.")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)