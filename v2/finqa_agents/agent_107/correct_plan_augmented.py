import argparse
from typing import List, Set

from tools_augmented import (
    find_derivative_types_containing,
    list_years_for_derivative,
    get_notional_record,
    convert_to_million,
    calculate_ratio,
)


# ---------------------------------------------------------------------------
# Helper utilities building a multi-hop deterministic "agentic" chain        
# ---------------------------------------------------------------------------


def _choose_unique(candidates: List[str], must_contain: str) -> str:
    """Return the single element in *candidates* that also contains *must_contain*.

    Raises if zero or many such elements are found so that the logic remains
    deterministic.
    """
    filtered = [c for c in candidates if must_contain in c.lower()]
    if len(filtered) != 1:
        raise ValueError(
            f"Could not uniquely identify derivative type with token '{must_contain}'."
        )
    return filtered[0]


def pick_target_year(a_years: List[int], b_years: List[int], desired: int) -> int:
    """Confirm *desired* appears in the intersection of the two lists and return it."""
    common: Set[int] = set(a_years).intersection(b_years)
    if desired not in common:
        raise ValueError(f"Desired year {desired} not present for both derivatives.")
    return desired


# ---------------------------------------------------------------------------
# Core deterministic pipeline                                                
# ---------------------------------------------------------------------------

TARGET_YEAR = 2003  # According to the question statement


def main():
    parser = argparse.ArgumentParser(
        description="Compute ratio of foreign-currency hedge to interest-rate swap notional for 2003."
    )
    parser.add_argument("--output", required=True, help="File to write final answer")
    args = parser.parse_args()

    # ---- Step 1: discover relevant derivative type names via fuzzy search ----
    hedge_candidates = find_derivative_types_containing("hedge")
    hedge_type = _choose_unique(hedge_candidates, "currency")  # expects 'foreign_currency_hedge'

    swap_candidates = find_derivative_types_containing("swap")
    swap_type = _choose_unique(swap_candidates, "interest_rate")  # expects 'interest_rate_swap'

    # ---- Step 2: verify that our target fiscal year is covered for both ----
    years_hedge = list_years_for_derivative(hedge_type)
    years_swap = list_years_for_derivative(swap_type)
    year = pick_target_year(years_hedge, years_swap, TARGET_YEAR)

    # ---- Step 3: fetch raw notional numbers (may be in millions or billions) ----
    hedge_record = get_notional_record(year, hedge_type)
    swap_record = get_notional_record(year, swap_type)

    # ---- Step 4: normalise the units so both values are in *millions* ----
    hedge_mn = convert_to_million(hedge_record["amount"], hedge_record["unit"])
    swap_mn = convert_to_million(swap_record["amount"], swap_record["unit"])

    # ---- Step 5: compute the ratio (rounded to 2 decimals) ----
    ratio = calculate_ratio(hedge_mn, swap_mn, precision=2)

    # ---- Step 6: persist the answer exactly as expected ----
    answer_str = f"{ratio:.2f}"
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()