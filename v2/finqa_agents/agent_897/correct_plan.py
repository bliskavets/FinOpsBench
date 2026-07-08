import argparse
from tools import (
    fetch_component_balance,
    absolute_value,
    calculate_percentage,
)

"""correct_plan.py
====================
This script represents the *ground-truth* reasoning chain for answering the
question:

    "What percent of gains were lost due to foreign currency hedges?"

Logical steps
-------------
1. Retrieve the 2007 accumulated OCI year-end balance for the "foreign currency
   translation" component.  This represents the total *gains* from currency
   translation that reside in OCI.  According to the synthetic DB this value is
   +368.8 (in millions).
2. Retrieve the 2007 year-end balance for the "foreign currency hedges"
   component.  Hedging losses appear as a negative amount: −45.4 (in millions).
3. Losses offset gains; only the magnitude matters for the percentage, so we
   take the absolute value of the hedge balance → 45.4.
4. Compute the percentage of gains that were lost due to hedging:
       |hedge losses| / translation gains × 100  ≈ 12.31 %
5. Format the result to two decimal places followed by the percent sign and
   write it to the file supplied via the --output argument.
"""


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent of gains lost due to foreign currency hedges using predefined tools.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be stored.")
    args = parser.parse_args()

    # Step 1 & 2: fetch balances
    translation_gain = fetch_component_balance("foreign currency translation", 2007)
    hedge_loss_raw = fetch_component_balance("foreign currency hedges", 2007)

    # Step 3: absolute value of hedge losses
    hedge_loss = absolute_value(hedge_loss_raw)

    # Step 4: percentage calculation
    percent_lost = calculate_percentage(hedge_loss, translation_gain)

    # Step 5: format to two decimal places
    answer = f"{percent_lost:.2f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
