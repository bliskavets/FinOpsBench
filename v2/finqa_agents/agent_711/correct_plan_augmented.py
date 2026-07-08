"""correct_plan_augmented.py
-------------------------------------------------
Uses the **augmented** toolset to compute the answer
for the task:
    What is the net change in the balance of the
    other unrealized comprehensive income in 2001?

The augmented schema requires multiple hops:
    1) Resolve the human-friendly alias "other_uci"
       to its numeric component_id.
    2) Fetch the balances for fiscal-year 2001 and
       the prior year 2000 using that component_id.
    3) Compute the arithmetic difference.
The final value is then written to the file path
supplied via the --output CLI argument.
"""
from __future__ import annotations

import argparse

from tools_augmented import (
    list_all_ci_aliases,            # exploratory (not strictly needed but   
                                    # demonstrates multi-hop behaviour)
    get_component_id_from_alias,
    get_balance_by_component_id,
    calculate_net_change,
)

# ---------------------------------------------------------------------------
# Implementation of the canonical solution plan
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", required=True, help="Path where the computed answer will be stored"
    )
    args = parser.parse_args()

    # Step 0 (optional): inspect available aliases — illustrates discovery.
    available_aliases = list_all_ci_aliases()
    if "other_uci" not in available_aliases:
        raise RuntimeError(
            "Expected alias 'other_uci' not found in database. Available: "
            + ", ".join(available_aliases)
        )

    # Step 1: map alias → component_id
    component_id = get_component_id_from_alias("other_uci")

    # Step 2: pull the two year-end balances needed for the net change
    bal_2001 = get_balance_by_component_id(component_id, 2001)
    bal_2000 = get_balance_by_component_id(component_id, 2000)

    # Step 3: compute the net change (2001 minus 2000)
    net_change = calculate_net_change(bal_2001, bal_2000)

    # Persist answer so that the evaluation harness can read it
    with open(args.output, "w") as f_out:
        f_out.write(str(net_change))


if __name__ == "__main__":
    main()
