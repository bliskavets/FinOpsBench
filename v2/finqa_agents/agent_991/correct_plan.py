import argparse

from tools import (
    get_operating_cash_flow_target,
    get_operating_cash_flow_shortfall,
    convert_million_to_billion,
    compute_percentage,
)


def main() -> None:
    """Derive the percentage cash-flow shortfall for 2011 using the public
    tool functions.  Writes the formatted percentage (e.g. "6.6%") to the
    file supplied via --output.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: retrieve the raw numeric figures via the tools
    year = 2011
    target_billion = get_operating_cash_flow_target(year)
    if target_billion is None:
        raise ValueError(f"Operating cash-flow target not found for {year}.")

    shortfall_million = get_operating_cash_flow_shortfall(year)
    if shortfall_million is None:
        raise ValueError(f"Operating cash-flow shortfall not found for {year}.")

    # Step 2: unify units (convert shortfall to billions)
    shortfall_billion = convert_million_to_billion(shortfall_million)

    # Step 3: compute the percentage shortfall
    percent_shortfall = compute_percentage(shortfall_billion, target_billion)

    # Step 4: round to a single decimal place and attach the percent symbol
    answer = f"{percent_shortfall:.1f}%"

    # Step 5: write result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
