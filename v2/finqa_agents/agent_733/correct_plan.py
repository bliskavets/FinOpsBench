import argparse
from tools import (
    get_pre_tax_earnings_institutional_client_services,
    calculate_percentage_change,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Step 1: fetch the required numeric inputs via the provided tools
    pre_tax_2014 = get_pre_tax_earnings_institutional_client_services(2014)
    pre_tax_2013 = get_pre_tax_earnings_institutional_client_services(2013)

    # Step 2: compute the percentage change using the helper tool
    pct_change = calculate_percentage_change(pre_tax_2014, pre_tax_2013)

    # Step 3: round to the nearest whole percent, per the disclosure style
    pct_change_rounded = round(pct_change)

    answer = f"{pct_change_rounded}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()