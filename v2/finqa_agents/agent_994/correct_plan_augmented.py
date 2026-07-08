import argparse
from tools_augmented import (
    get_company_id,
    get_yearly_value_for_company,
    calculate_roi,
)


def format_percentage(value: float) -> str:
    """Format a float as a percentage string with minimal trailing zeros."""
    if value.is_integer():
        return f"{int(value)}%"
    # keep up to 2 decimals then strip superfluous zeros / dot
    return f"{value:.2f}".rstrip("0").rstrip(".") + "%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path to output file where the answer will be written"
    )
    args = parser.parse_args()

    # Parameters gleaned from the natural-language question
    company_name = "Teleflex Incorporated"
    buy_year = 2012
    sell_year = 2017

    # 1. Resolve company name to internal id
    company_id = get_company_id(company_name)

    # 2. Fetch index values for purchase and sale years
    initial_value = get_yearly_value_for_company(company_id, buy_year)
    final_value = get_yearly_value_for_company(company_id, sell_year)

    # 3. Compute ROI percentage
    roi_pct = calculate_roi(initial_value, final_value)

    # 4. Human-readable formatting (e.g., 268%)
    answer = format_percentage(roi_pct)

    # 5. Persist result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()