import argparse
from tools_augmented import (
    get_total_unconditional_purchase_obligations,
    get_obligation_items_for_category,
)

"""
correct_plan_augmented.py
-------------------------
Reference (ground-truth) multi-hop solution that consumes only the
high-level business-oriented helpers defined in *tools_augmented.py*.
Steps required:
  1.  Obtain the grand total of unconditional purchase obligations
      recorded in the `purchase_schedule` table via
      ``get_total_unconditional_purchase_obligations()``.
  2.  Retrieve *all* obligation items that fall under the "helium"
      category using ``get_obligation_items_for_category('helium')``.
  3.  Aggregate the individual item amounts to compute the overall
      helium-related obligations (two rows in the augmented DB).
  4.  Compute the percentage share, round to two decimals, format as a
      string with a trailing percent sign.
The script accepts ``--output`` and writes the final answer there so the
assessment harness can compare it with the agent’s response.
"""

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to store the answer")
    args = parser.parse_args()

    # --- Step 1: grand total of all purchase obligations ---------------
    total_obligations: float = get_total_unconditional_purchase_obligations()

    # --- Step 2 & 3: gather and aggregate helium-specific entries ------
    helium_items = get_obligation_items_for_category("helium")
    helium_total = sum(item["amount"] for item in helium_items)

    # --- Step 4: compute percentage ------------------------------------
    percentage = (helium_total / total_obligations) * 100.0
    answer = f"{percentage:.2f}%"  # two-decimal format

    # -------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
