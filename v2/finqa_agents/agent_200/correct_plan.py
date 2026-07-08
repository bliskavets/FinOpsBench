import argparse
from typing import List

# Import the tool functions that were defined in tools.py.  The "agent" (or in
# this case our deterministic script) must rely exclusively on these
# abstractions rather than talking to the database directly.
from tools import (
    list_available_classifications,
    get_asset_names_by_classification,
    get_asset_amount_millions,
)

def identify_current_asset_classification() -> str:
    """Return the exact classification label that corresponds to *current assets*.

    The database might contain several classification buckets (current_asset,
    liability, etc.).  We first retrieve every distinct label and then pick the
    one that semantically represents current assets.  This keeps the logic
    resilient in case the actual label changes in a future DB version (e.g.
    "current assets" vs. "current_asset").
    """
    possible_labels: List[str] = list_available_classifications()
    for label in possible_labels:
        normalized = label.lower().replace(" ", "_")
        if "current" in normalized and "asset" in normalized:
            return label  # Found the bucket that holds current assets
    raise RuntimeError("Could not locate the current-asset classification in DB")

def compute_total_current_assets_millions() -> int:
    """Compute the sum of all *current asset* amounts (already in millions)."""
    current_label = identify_current_asset_classification()

    # 1-hop: retrieve the names that belong to that classification.
    current_asset_names: List[str] = get_asset_names_by_classification(current_label)

    # 2-hop: for each asset name, call another tool to fetch its amount.
    total = 0
    for asset in current_asset_names:
        amount = get_asset_amount_millions(asset)
        if amount is None:
            raise RuntimeError(f"Missing amount for asset: {asset}")
        total += amount

    return total

def main():
    parser = argparse.ArgumentParser(description="Correct plan to compute total current assets (in millions)")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    result_value = compute_total_current_assets_millions()

    # Persist the answer so the evaluation harness can read it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(result_value))

if __name__ == "__main__":
    main()
