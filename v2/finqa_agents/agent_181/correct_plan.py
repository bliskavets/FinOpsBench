import argparse
from tools import (
    get_company_total_return,
    calculate_percentage_change,
    format_percentage,
)


COMPANY_NAME = "royal caribbean cruises ltd ."
LABEL_START = "12/14"
LABEL_END = "12/15"


def main(output_path: str):
    # 1. Fetch the indexed total-return values for the two year-end labels
    start_value = get_company_total_return(COMPANY_NAME, LABEL_START)
    end_value = get_company_total_return(COMPANY_NAME, LABEL_END)

    # 2. Compute the percentage change between the two values
    pct_change = calculate_percentage_change(start_value, end_value)

    # 3. Format the result as a percentage string with one decimal place
    answer = format_percentage(pct_change, decimals=1)

    # 4. Persist the answer so the evaluation harness can read it
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute 2014→2015 performance change for Royal Caribbean Cruises Ltd.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()
    main(args.output)
