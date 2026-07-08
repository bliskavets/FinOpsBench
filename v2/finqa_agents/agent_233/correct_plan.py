import argparse

from tools import (
    get_asset_retirement_obligation_for_year,
    compute_percentage_increase,
    format_percentage,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percent increase in ARO from 2008 to 2009 using provided tools"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the final answer string will be written",
    )
    args = parser.parse_args()

    # Step-1: fetch the required values through the abstraction layer (tools)
    value_2009 = get_asset_retirement_obligation_for_year(2009)
    value_2008 = get_asset_retirement_obligation_for_year(2008)

    # Step-2: compute the percentage change utilising the dedicated helper
    perc_increase = compute_percentage_increase(value_2009, value_2008)

    # Step-3: pretty-print / format the result as required by stakeholders
    answer = format_percentage(perc_increase, decimals=1)

    # Persist answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
