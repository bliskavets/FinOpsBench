import argparse
from typing import List, Dict

# Import the public tooling layer that sits on top of the augmented DB
from tools_augmented import (
    list_available_years,
    search_metrics,
    get_metric_value,
    calculate_percent_change,
)


# ---------------------------------------------------------------------------
#  Helper functions – these mimic the reasoning steps an LLM agent is
#  expected to perform when facing the same tool set.
# ---------------------------------------------------------------------------

def _find_basic_net_income_metric() -> Dict:
    """Return the *metric* dict that corresponds to BASIC net income available
    for common shares.

    The DB may contain several metrics containing the words "net income", so we
    perform a keyword search first and then pick the one whose *name* exactly
    equals the canonical identifier we expect.
    """
    # 1. Broad search by keywords (could return multiple candidates)
    candidates = search_metrics("net income")

    # 2. Narrow down to the exact one we need
    target_name = "basic_net_income_available_for_common_shares"
    for m in candidates:
        if m["name"] == target_name:
            return m

    raise RuntimeError("Could not locate the basic net income metric in the DB.")


def _pick_years(years_available: List[int]) -> tuple[int, int]:
    """Validate that 2001 and 2002 are present and return them as a tuple."""
    if 2001 not in years_available or 2002 not in years_available:
        raise ValueError("Both 2001 and 2002 must be present in the database.")
    return 2001, 2002


# ---------------------------------------------------------------------------
#  Main calculation routine
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent change in basic net income available for common shares from 2001 to 2002 using the AUGMENTED tool set."
    )
    parser.add_argument("--output", required=True, help="File to save the answer in.")
    args = parser.parse_args()

    # Step 1: Discover which fiscal years exist in the DB
    years = list_available_years()

    # Step 2: Ensure the target years are available (and get them)
    y_2001, y_2002 = _pick_years(years)

    # Step 3: Locate the correct metric record through a keyword search
    metric = _find_basic_net_income_metric()
    metric_id = metric["metric_id"]

    # Step 4: Retrieve the two numeric values we need
    val_2001 = get_metric_value(metric_id, y_2001)
    val_2002 = get_metric_value(metric_id, y_2002)

    # Step 5: Compute the percent change using the helper from the tools module
    pct_change = calculate_percent_change(val_2001, val_2002)

    # Step 6: Format identically to the reference answer (one decimal place)
    answer = f"{pct_change:.1f}%"

    # Persist
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
