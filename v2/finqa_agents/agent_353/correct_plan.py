import argparse
from tools import (
    get_initial_investment_value,
    get_final_value_2012,
    calculate_percentage_growth,
)


def main(output_path: str):
    """Derive the answer for the question using the public tools.

    Steps:
        1. Fetch baseline S&P 500 cumulative-return value for 31-Dec-2007.
        2. Fetch cumulative-return value for 31-Dec-2012.
        3. Compute percentage growth between the two values.
        4. Round to two decimals and append the percent sign.
    """
    start_value = get_initial_investment_value("s&p 500")
    end_value = get_final_value_2012("s&p 500")
    growth_pct = calculate_percentage_growth(start_value, end_value)

    answer = f"{growth_pct:.2f}%"  # Format as required

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute S&P 500 growth based on provided tools")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()
    main(args.output)
