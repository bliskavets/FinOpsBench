import argparse
from tools import get_index_value, calculate_roi


def format_percentage(value: float) -> str:
    """Helper to format a float as a percentage string without trailing zeros."""
    if value.is_integer():
        return f"{int(value)}%"
    else:
        # keep up to 2 decimal places, strip trailing zeros and dot
        return f"{value:.2f}".rstrip("0").rstrip(".") + "%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where answer will be written")
    args = parser.parse_args()

    # Problem parameters derived from the natural-language question
    company = "Teleflex Incorporated"
    purchase_year = 2012
    sale_year = 2017

    # Step 1: Retrieve index values for the purchase and sale years
    initial_value = get_index_value(company, purchase_year)
    final_value = get_index_value(company, sale_year)

    # Step 2: Compute ROI percentage
    roi_percentage = calculate_roi(initial_value, final_value)

    # Step 3: Format ROI for human-readable answer
    answer = format_percentage(roi_percentage)

    # Persist answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()