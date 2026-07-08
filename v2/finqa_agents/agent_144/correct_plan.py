import argparse
from typing import List, Tuple

# Import the high-level tools crafted in step 3
from tools import (
    get_gaap_nonoperating_income,
    list_tax_benefits,
    compute_ratio_percentage,
)

# ---------------------------------------------------------------------------
# Utility helpers specific to the *solution strategy* (not exposed as tools)
# ---------------------------------------------------------------------------

def pick_2013_charitable_tax_benefit(entries: List[Tuple[str, float]]) -> float:
    """From a list of (description, amount) pairs choose the entry that
    relates to the charitable contribution tax benefit recorded in 2013.

    The heuristic is straightforward: look for the word *charitable* in the
    description.  If multiple matches exist, take their *sum* (defensive coding
    – the synthetic DB currently has exactly one such row, but the logic is
    future-proof).  If none match, raise an error.
    """
    selected = [amt for desc, amt in entries if "charitable" in desc.lower()]
    if not selected:
        raise ValueError("Could not locate the 2013 charitable-contribution tax benefit entry.")
    return sum(selected)


# ---------------------------------------------------------------------------
# Main routine: orchestrates the tool calls to compute the final answer
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the tax-benefit percentage of GAAP non-operating income for 2013.")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # 1️⃣  Retrieve the base figures via the provided tools
    gaap_nonop_2013 = get_gaap_nonoperating_income(2013)
    tax_entries_2013 = list_tax_benefits(2013)

    # 2️⃣  Select the specific tax benefit linked to the charitable contribution
    tax_benefit = pick_2013_charitable_tax_benefit(tax_entries_2013)

    # 3️⃣  Compute the percentage (answer formatted like "41.4%")
    answer = compute_ratio_percentage(tax_benefit, gaap_nonop_2013)

    # 4️⃣  Persist the result so that the evaluation harness can pick it up
    with open(args.output, "w") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
