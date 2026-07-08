import argparse
from pathlib import Path

# Import the abstractions provided for interacting with the synthetic DB
from tools import (
    get_valuation_allowance_balance,
    calculate_percentage_change,
    format_percentage,
)


# ---------------------------------------------------------------------------
# Correct plan for answering the question
# ---------------------------------------------------------------------------
# Question (paraphrased):
#     How much did the company’s valuation allowance decrease from 2010 to 2012?
#
# Required interpretation:
#   * "from 2010 to 2012" means we take the opening balance of the year 2010
#     (January 1 2010) as the starting point and the closing balance of the year
#     2012 (December 31 2012) as the ending point.
#   * We then compute the percentage change ‑ this will be negative because the
#     allowance decreased.
#   * Finally, format that percentage with one decimal place and the % sign.
#
# Using the available tools, the steps are:
#   1. Fetch balance at 2010-01-01 using get_valuation_allowance_balance.
#   2. Fetch balance at 2012-12-31 using the same tool.
#   3. Pass the two numbers to calculate_percentage_change to obtain the raw
#      percentage (float).
#   4. Feed that float into format_percentage (with one decimal place) to obtain
#      the human-readable answer string.
#   5. Persist the answer to the --output location.


def main(output_path: str):
    # Step 1 & 2: obtain the necessary balances
    start_balance = get_valuation_allowance_balance("2010-01-01")
    end_balance = get_valuation_allowance_balance("2012-12-31")

    # Step 3: compute percentage change
    pct_change = calculate_percentage_change(start_balance, end_balance)

    # Step 4: format the value with one decimal place
    answer = format_percentage(pct_change, decimals=1)

    # Step 5: write the answer
    Path(output_path).write_text(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Derive the correct answer for the valuation-allowance question.")
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    main(args.output)
