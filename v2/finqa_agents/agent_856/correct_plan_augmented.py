import argparse
from typing import List, Tuple

# All helper "tools" for the augmented DB live here
import tools_augmented as tools

###############################################################################
# Helper – robustly locate the internal *item_id* for «retail electric price»
###############################################################################

def _locate_retail_item_id() -> int:
    """Return the *item_id* of the variance called exactly
    "retail electric price" (case-insensitive, leading / trailing spaces
    ignored).  The search intentionally walks through the category → item
    indirection so that an agent must chain several tool calls in its own
    reasoning.  We also fall back to the direct helper if the walk fails so
    that subtle whitespace / capitalisation issues do not break execution.
    """

    target_name = "retail electric price"

    # 1️⃣  Primary path – enumerate every category then every item inside it
    for cat in tools.list_variance_categories():
        for item in tools.list_items_in_category(cat):
            # Normalise both sides to avoid surprises (e.g. hidden spaces)
            if item.strip().lower() == target_name:
                return tools.get_item_id(item)

    # 2️⃣  Fallback – ask the DB directly (will raise if truly absent)
    return tools.get_item_id(target_name)

###############################################################################
# Helper – choose the correct «from_year → to_year» comparison window
###############################################################################

def _select_year_window() -> Tuple[int, int]:
    """Return the *from_year*, *to_year* window that corresponds to the
    business question (2015 ➜ 2016).

    The Entergy 10-K excerpt explicitly discusses the change **from 2015 to
    2016**.  Therefore we first check whether that pair is present in the DB;
    if so we lock it in.  Only if the pair is missing (highly unlikely unless
    the dataset is changed) do we fall back to a generic scan for the first
    consecutive pair that contains a variance value for the retail item.
    """

    years: List[int] = tools.list_available_years()
    if 2015 in years and 2016 in years:
        return 2015, 2016

    # -------- Fallback (should not trigger with the current dataset) --------
    retail_id = _locate_retail_item_id()
    years_sorted = sorted(years)
    for idx in range(len(years_sorted) - 1):
        fy, ty = years_sorted[idx], years_sorted[idx + 1]
        try:
            tools.get_variance_amount(retail_id, fy, ty)
            return fy, ty
        except Exception:
            continue

    raise RuntimeError("Could not identify a suitable year-on-year window.")

###############################################################################
# Main computational routine – returns the final answer as a formatted string
###############################################################################

def compute_retail_price_portion() -> str:
    """Compute what percentage of the *net-revenue change* is attributable to
    the *retail electric price* variance.  The result is formatted with one
    decimal place followed by the percent sign (e.g. "82.6%")."""

    # Step 1 – obtain internal identifiers & years
    retail_item_id = _locate_retail_item_id()
    from_year, to_year = _select_year_window()

    # Step 2 – fetch raw numbers
    net_change = tools.compute_net_revenue_change(from_year, to_year)
    if net_change == 0:
        raise ValueError("Net-revenue change is zero – division by zero error.")

    retail_delta = tools.get_variance_amount(retail_item_id, from_year, to_year)

    # Step 3 – compute percentage & format
    pct = retail_delta / net_change * 100.0
    return f"{pct:.1f}%"  # one decimal place

###############################################################################
# CLI entry-point – mirrors the structure used throughout the repository
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Correct augmented plan – Entergy question")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = compute_retail_price_portion()

    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(answer)


if __name__ == "__main__":
    main()
