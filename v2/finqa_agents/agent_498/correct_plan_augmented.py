import argparse

# Import the *augmented* toolset that hides the data behind multiple helper
# abstractions.  We purposefully avoid the single-call convenience wrapper so
# that the solution remains a clear, multi-hop demonstration of how an agent
# could compose the available tools.
from tools_augmented import (
    fetch_financial_amount,  # pull specific <segment, metric, year> numbers
    diff,                    # arithmetic difference helper
    percent,                 # convert difference to percentage of baseline
)

def compute_isgs_net_sales_percent_change(start_year: int, end_year: int) -> str:
    """Return formatted percent change in IS&GS net sales from *start_year* → *end_year*.

    The calculation follows three explicit hops that mirror the reasoning an
    agent must perform using the individual tools provided in tools_augmented:

    1. Retrieve the two required net-sales figures (via `fetch_financial_amount`).
    2. Compute the absolute change (via `diff`).
    3. Turn that absolute change into a percent of the baseline year (via `percent`).
    """

    # 1) Pull values for the Information Systems & Global Solutions segment
    baseline_val = fetch_financial_amount("IS&GS", "net_sales", start_year)
    comparison_val = fetch_financial_amount("IS&GS", "net_sales", end_year)

    # 2) Absolute difference (end − start)
    absolute_change = diff(comparison_val, baseline_val)

    # 3) Convert to percentage relative to the baseline (start_year)
    pct_change = percent(absolute_change, baseline_val)

    # 4) Format to one decimal place to match reporting conventions
    return f"{pct_change:.1f}%"


def main(output_path: str):
    answer = compute_isgs_net_sales_percent_change(2012, 2013)
    with open(output_path, "w") as fp:
        fp.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the percent change in IS&GS net sales from 2012 to 2013 using the augmented toolset"
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    main(args.output)
