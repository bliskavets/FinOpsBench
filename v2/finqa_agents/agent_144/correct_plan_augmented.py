import argparse
from typing import List, Tuple

# Import the augmented tool-set
from tools_augmented import (
    list_income_statement_items,
    list_tax_items,
    get_tax_item_components,
    compute_ratio_percentage,
    sum_amounts,
)

# ---------------------------------------------------------------------------
# Helper utilities – **specific to the reasoning logic** (not exposed as tools)
# ---------------------------------------------------------------------------

def pick_gaap_nonoperating_income_2013() -> float:
    """Locate the GAAP non-operating income for 2013.

    Strategy:
      1. Use `list_income_statement_items` filtered to the *nonoperating*
         category.
      2. From the returned rows pick the one whose `item_name` equals
         "nonoperating_income_gaap" (case-insensitive).
    """
    items: List[Tuple[str, float]] = list_income_statement_items(2013, category="nonoperating")
    for name, amount in items:
        if name.lower() == "nonoperating_income_gaap":
            return amount  # already in millions
    raise ValueError("GAAP non-operating income for 2013 not found in DB.")


def pick_charitable_tax_benefit_2013() -> float:
    """Retrieve the *benefit* amount associated with the charitable tax item.

    Multi-hop path:
      1. List all tax items for 2013.
      2. Identify the ID whose description contains the word "charitable".
      3. Pull its components via `get_tax_item_components`, restricted to
         component_type == "benefit".
      4. Sum the individual component amounts (defensive coding).
    """
    tax_items: List[Tuple[int, str]] = list_tax_items(2013)

    # Identify the relevant tax_item_id(s)
    relevant_ids = [tid for tid, desc in tax_items if "charitable" in desc.lower()]
    if not relevant_ids:
        raise ValueError("No charitable tax item found for 2013.")

    benefits: List[float] = []
    for tid in relevant_ids:
        comps = get_tax_item_components(tid, component_type="benefit")
        # comps is List[Tuple[str, float]] -> we only care about the float
        benefits.extend([amt for _ctype, amt in comps])

    if not benefits:
        raise ValueError("Charitable tax item has no benefit component recorded.")

    return sum_amounts(benefits)

# ---------------------------------------------------------------------------
# Main orchestration – mirrors the *optimal* reasoning path for the agent
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the tax benefit as a percentage of GAAP non-operating income for 2013 (augmented DB version)."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1️⃣  – fetch GAAP non-operating income (denominator)
    gaap_nonop_income = pick_gaap_nonoperating_income_2013()  # -> 116.0

    # Step 2️⃣  – fetch tax benefit linked to charitable contribution (numerator)
    charitable_tax_benefit = pick_charitable_tax_benefit_2013()  # -> 48.0

    # Step 3️⃣  – compute percentage
    answer = compute_ratio_percentage(charitable_tax_benefit, gaap_nonop_income)

    # Persist the answer so evaluation harness can verify it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
