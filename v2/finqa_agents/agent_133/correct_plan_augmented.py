import argparse
from tools_augmented import (
    list_subsidiaries_by_category,
    get_financial_metric,
    calculate_growth_rate,
)


def compute_total_surplus_for_year(category: str, year: int) -> float:
    """Aggregate statutory surplus across all subsidiaries in *category* for *year*."""
    subsidiaries = list_subsidiaries_by_category(category)
    if not subsidiaries:
        raise ValueError(f"No subsidiaries found for category '{category}'.")

    total = 0.0
    for sub in subsidiaries:
        val = get_financial_metric(sub, "statutory_surplus", year)
        total += val
    return total


def main(output_path: str):
    category = "property_and_casualty"

    # 1. Compute aggregated statutory surplus for 2011 and 2012.
    surplus_2011 = compute_total_surplus_for_year(category, 2011)
    surplus_2012 = compute_total_surplus_for_year(category, 2012)

    # 2. Calculate growth rate (percentage form)
    growth_pct = calculate_growth_rate(surplus_2012, surplus_2011, as_percentage=True)

    # 3. Round to one decimal place to match expected formatting
    answer = f"{round(growth_pct, 1)}%"

    # 4. Persist answer
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    main(args.output)