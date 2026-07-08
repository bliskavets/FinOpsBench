import argparse

# Augmented toolset imports (step 6)
from tools_augmented import (
    search_items,
    get_item_id,
    get_yearly_balance,
    compute_percentage_change,
)

# ---------------------------------------------------------------------------
# Config / constants
# ---------------------------------------------------------------------------
TARGET_ITEM_CANONICAL = "common shareholders 2019 equity"
NEW_YEAR = 2014
OLD_YEAR = 2013


# ---------------------------------------------------------------------------
# Helper functions (multi-hop path)
# ---------------------------------------------------------------------------

def _discover_target_item() -> str:
    """First hop – find the canonical item name via keyword search."""
    candidates = search_items("shareholders")  # broad search keyword
    for name in candidates:
        if name.lower() == TARGET_ITEM_CANONICAL.lower():
            return name
    raise RuntimeError("Target equity item not found via search_items().")


def _fetch_balances(item_name: str, years=(NEW_YEAR, OLD_YEAR)) -> tuple:
    """Second hop – translate *item_name* → item_id, then pull yearly balances."""
    item_id = get_item_id(item_name)
    balances = tuple(get_yearly_balance(item_id, yr) for yr in years)
    return balances


# ---------------------------------------------------------------------------
# Main execution (glues all hops together)
# ---------------------------------------------------------------------------

def main(output_path: str):
    # 1. Discover the exact item name (could have been misspelled in prompt)
    canonical_name = _discover_target_item()

    # 2. Retrieve numeric balances for the requested years
    balance_new, balance_old = _fetch_balances(canonical_name)

    # 3. Compute the formatted percentage change
    answer = compute_percentage_change(balance_new, balance_old, decimals=1)

    # 4. Persist answer for evaluation harness
    with open(output_path, "w") as f:
        f.write(answer)


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute % change in common shareholders 2019 equity (augmented).")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
