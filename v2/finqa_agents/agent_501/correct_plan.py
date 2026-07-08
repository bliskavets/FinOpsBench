import argparse
from tools import (
    get_net_income,
    get_net_revenue,
    calculate_percentage,
    format_as_percentage,
)

# -----------------------------------------------------------------------------
# correct_plan.py
# -----------------------------------------------------------------------------
# This script reproduces the “human-expert” chain-of-thought for the task using
# ONLY the public tools defined in tools.py.  No direct SQL or hidden constants
# are used – every numeric value flows through at least one tool, ensuring that
# the procedure an agent must discover is faithfully mirrored here.
# -----------------------------------------------------------------------------

def main(output_path: str):
    """Compute the 2006 pro-forma net profit margin and write it to output_path."""

    # 1) Fetch the individual financial statement figures via the provided tools
    net_income_2006 = get_net_income(2006)
    net_revenue_2006 = get_net_revenue(2006)

    # 2) Convert those raw numbers into the desired metric (net profit margin)
    percentage_value = calculate_percentage(net_income_2006, net_revenue_2006)

    # 3) Pretty-print the numeric result so that it matches the expected answer
    answer = format_as_percentage(percentage_value, decimals=1)

    # 4) Persist the answer so the evaluation harness can read it
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute pro-forma 2006 net profit margin using public tools"
    )
    parser.add_argument("--output", required=True, help="Destination file path")
    args = parser.parse_args()
    main(args.output)
