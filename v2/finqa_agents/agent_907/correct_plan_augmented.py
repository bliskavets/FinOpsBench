import argparse

from tools_augmented import (
    get_category_id,
    get_period_id,
    get_obligation_amount,
    calculate_percentage,
)

"""
correct_plan_augmented.py
=========================
Deterministic reference implementation that demonstrates how the
question can be answered *exclusively* by chaining the public tools
exposed in tools_augmented.py.  This is the path the agent is expected
to discover and follow (or an equivalent one).

Question (for reference only – NOT exposed to the agent):
    "In 2007 what was the percent of the total long-term debt obligations?"

Logical steps implemented below:
    1. Resolve the textual obligation category into its internal id.
    2. Resolve the label "2007" into its internal period id.
    3. Resolve the label "total" into its internal period id.
    4. Fetch the monetary amount for (category_id, period_id=2007).
    5. Fetch the monetary amount for (category_id, period_id=total).
    6. Compute the percentage of 2007 amount relative to total.
    7. Persist the answer (e.g. "30.3%") to the --output path.

The code purposefully mirrors a multi-hop trajectory (≥3 tool calls
before final calculation) so that future evaluations of reasoning depth
remain meaningful.
"""

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Compute the share of 2007 long-term debt obligations relative to "
            "the total, using only the augmented public tools."
        )
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Path to the file where the final answer will be written.",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: identify the obligation category we care about
    # ------------------------------------------------------------------
    category_name = "long-term debt obligations"
    category_id = get_category_id(category_name)

    # ------------------------------------------------------------------
    # Step 2: resolve the relevant periods ("2007" and "total")
    # ------------------------------------------------------------------
    period_id_2007 = get_period_id("2007")
    period_id_total = get_period_id("total")

    # ------------------------------------------------------------------
    # Step 3: retrieve the numeric amounts (in millions)
    # ------------------------------------------------------------------
    amount_2007 = get_obligation_amount(category_id, period_id_2007)
    amount_total = get_obligation_amount(category_id, period_id_total)

    # ------------------------------------------------------------------
    # Step 4: derive the required percentage, formatted with one decimal
    # ------------------------------------------------------------------
    answer = calculate_percentage(amount_2007, amount_total, precision=1)

    # ------------------------------------------------------------------
    # Step 5: persist the answer for downstream evaluation
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
