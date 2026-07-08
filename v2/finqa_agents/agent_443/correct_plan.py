import argparse
from typing import List, Optional

# Import ONLY the high-level helper tools that are exposed to the agent / solver.
from tools import (
    list_all_settlements,
    get_settlement_id,
    get_element_amount_million,
    get_total_amount_million,
    calculate_percentage,
)

###############################################################################
# “Correct plan” reference implementation                                      #
# --------------------------------------------------------------------------- #
# The job is to answer:                                                       #
#     "What percentage of the settlement was due to license agreements?"      #
#                                                                             #
# A settlement can have many monetary elements (past damages, license fees,   #
# etc.).  We must:                                                            #
#   1. pick the relevant settlement (only one exists in the synthetic DB, but #
#      we will still do it programmatically so the logic survives database    #
#      extensions later on);                                                  #
#   2. fetch the *license agreement* amount and the *total* amount;           #
#   3. compute `license / total` as a percentage;                             #
#   4. output the result as a string such as "22%".                           #
###############################################################################


def _choose_target_settlement(candidates: List[str]) -> Optional[str]:
    """Heuristic: pick the settlement that involves both companies mentioned
    in the scenario (Edwards & Medtronic).  If nothing matches, fall back to
    the first one (there is at least one by construction)."""
    lowered = [c.lower() for c in candidates]
    for original, low in zip(candidates, lowered):
        if "edwards" in low and "medtronic" in low:
            return original
    # Fallback – realistic environments may have only a single settlement.
    return candidates[0] if candidates else None


def solve_task() -> str:
    # 1️⃣  Discover available settlements.
    settlement_names = list_all_settlements()
    if not settlement_names:
        raise RuntimeError("No settlements present in the database – cannot proceed.")

    # 2️⃣  Select the most plausible settlement from the list.
    target_name = _choose_target_settlement(settlement_names)
    if target_name is None:
        raise RuntimeError("Failed to identify target settlement for the task.")

    # 3️⃣  Resolve its internal identifier.
    settlement_id = get_settlement_id(target_name)
    if settlement_id is None:
        raise RuntimeError(f"Could not resolve settlement id for '{target_name}'.")

    # 4️⃣  Retrieve the monetary figures.
    license_amt = get_element_amount_million(settlement_id, "license agreement")
    total_amt = get_total_amount_million(settlement_id)

    # 5️⃣  Compute and format the percentage.
    return calculate_percentage(license_amt, total_amt, decimals=0)


def main(output_path: str):
    answer = solve_task()
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reference solver for the settlement percentage question.")
    parser.add_argument("--output", required=True, help="Where to write the answer.")
    args = parser.parse_args()
    main(args.output)
