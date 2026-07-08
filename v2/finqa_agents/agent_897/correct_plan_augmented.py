import argparse
from tools_augmented import (
    list_components_by_category,
    get_year_end_balance,
    absolute_amount,
    ratio,
    ratio_to_percentage,
)

"""correct_plan_augmented.py
================================
Ground-truth reasoning chain that solves the task *using only the public
interface exposed in tools_augmented.py*.
The solution purposefully goes through several tool calls so that it mirrors a
multi-hop path an agent is expected to discover.

Target question
---------------
    "What percent of gains were lost due to foreign currency hedges?"

High-level logic
----------------
1. Enumerate all OCI components that belong to the "currency" category.  This
   produces a list that includes, among others, the two components of interest
   (translation gains and hedge losses).
2. Pick the relevant components from that list and fetch their 2007 year-end
   *pre-tax* balances.
3. Hedge balance is negative (a loss).  Convert it to a positive magnitude with
   `absolute_amount` so that we get the size of the loss.
4. Compute the ratio of the loss to the translation gain using `ratio`.
5. Turn the ratio into a percentage figure with `ratio_to_percentage` and
   format the result with two decimal places followed by the percent sign.
"""


def main():
    parser = argparse.ArgumentParser(
        description="Compute percent of gains lost due to foreign currency hedges using augmented tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: discover currency-related components (exploratory hop)
    # ------------------------------------------------------------------
    currency_components = list_components_by_category("currency")

    # We know the formal names we are after; verify they are indeed present.
    if "foreign currency translation" not in currency_components or "foreign currency hedges" not in currency_components:
        raise ValueError("Required components not present in currency category list.")

    # ------------------------------------------------------------------
    # Step 2: fetch 2007 balances for both components
    # ------------------------------------------------------------------
    translation_gain = get_year_end_balance("foreign currency translation", 2007)
    hedge_balance   = get_year_end_balance("foreign currency hedges", 2007)

    # ------------------------------------------------------------------
    # Step 3: magnitude of hedge loss (absolute value)
    # ------------------------------------------------------------------
    hedge_loss_magnitude = absolute_amount(hedge_balance)

    # ------------------------------------------------------------------
    # Step 4 & 5: ratio → percentage → formatted answer
    # ------------------------------------------------------------------
    loss_ratio = ratio(hedge_loss_magnitude, translation_gain)
    percent    = ratio_to_percentage(loss_ratio)

    answer = f"{percent:.2f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
