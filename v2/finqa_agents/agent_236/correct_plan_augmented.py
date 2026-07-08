import argparse
from tools_augmented import list_available_fiscal_years, get_metric_value_for_year


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # 1. Discover every fiscal year for which valuation data exists
    years_available = list_available_fiscal_years()
    if not years_available:
        raise RuntimeError("No fiscal years present in database – cannot proceed")

    # 2. Restrict analysis to the 2015-2017 inclusive window called for in the prompt
    target_years = [yr for yr in years_available if 2015 <= yr <= 2017]
    if not target_years:
        raise RuntimeError("Requested fiscal-year window absent from DB")

    # 3. For each of those years, obtain the *beginning balance* metric
    beginning_balances = {}
    for yr in target_years:
        bal = get_metric_value_for_year(yr, "beginning balance")
        beginning_balances[yr] = bal

    # 4. Determine the maximum beginning balance across the three years
    highest_value = max(beginning_balances.values())

    # 5. Persist result so the evaluation harness can compare answers
    with open(args.output, "w") as f:
        f.write(str(highest_value))


if __name__ == "__main__":
    main()
