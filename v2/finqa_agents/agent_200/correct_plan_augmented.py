import argparse
from typing import List

# Import the augmented toolset -------------------------------------------------
from tools_augmented import (
    list_all_classification_codes,
    get_classification_info,
    get_assets_under_classification,
    list_available_years,
    get_asset_amount_for_year,
)

# -----------------------------------------------------------------------------
# Helper functions -------------------------------------------------------------
# -----------------------------------------------------------------------------

def find_current_asset_code() -> str:
    """Return the classification *code* whose human‐readable description
    denotes current assets (e.g. description == "current_asset").
    """
    for code in list_all_classification_codes():
        info = get_classification_info(code)
        desc_norm = info["description"].lower().replace(" ", "_")
        if "current" in desc_norm and "asset" in desc_norm:
            return code
    raise RuntimeError("Unable to identify classification code for current assets.")


def choose_target_year() -> int:
    """Pick the fiscal year relevant to the acquisition table – 2011.

    The DB stores several years; we confirm 2011 is present to avoid hard-coding
    the YEARS list.  If not present, fail loudly.
    """
    years: List[int] = list_available_years()
    if 2011 not in years:
        raise RuntimeError("Fiscal year 2011 not found in DB – data inconsistency.")
    return 2011


def compute_total_current_assets() -> int:
    """Compute the sum (in millions) of all current assets for fiscal-year 2011.

    This intentionally follows a *multi-hop* tool-calling chain:
        1. Identify classification code (using 2 tools).
        2. Enumerate asset names under that classification.
        3. For each name, fetch its 2011 amount.
    """
    ca_code = find_current_asset_code()
    ca_assets: List[str] = get_assets_under_classification(ca_code)
    year = choose_target_year()

    total = 0
    for asset in ca_assets:
        amt = get_asset_amount_for_year(asset, year)
        if amt is None:
            raise RuntimeError(f"Missing amount for {asset} in {year}.")
        total += amt
    return total


# -----------------------------------------------------------------------------
# CLI entry-point --------------------------------------------------------------
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Compute total current assets (in millions) using augmented tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    answer = compute_total_current_assets()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(answer))


if __name__ == "__main__":
    main()