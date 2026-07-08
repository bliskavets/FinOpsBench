import argparse
from typing import List

# Import the higher-level helper tools that wrap the augmented DB
from tools_augmented import (
    list_years_for_metric,
    fetch_quarterly_metric,
    sum_quarters,
)


# ---------------------------------------------------------------------------
# Helper functions (pure Python – no DB access here)
# ---------------------------------------------------------------------------

def filter_years(years: List[int], start: int, end: int) -> List[int]:
    """Return only those *years* that fall within the inclusive [start, end] window."""
    return [y for y in years if start <= y <= end]


def compute_average(values: List[float]) -> float:
    """Compute the average of the supplied numeric values rounded to 1-decimal place."""
    if not values:
        raise ValueError("No numeric values supplied – cannot compute an average.")
    return round(sum(values) / len(values), 1)


# ---------------------------------------------------------------------------
# Main routine that strings together the TOOL CALLS in the correct order.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the average capital expenditures (in millions) for 2011-2013 using the augmented toolset."
    )
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    # Step 1: Discover which fiscal years actually have CAPEX data recorded.
    all_capex_years = list_years_for_metric("CAPEX")  # TOOL CALL ①

    # Step 2: Keep only the years we care about (2011-2013).
    target_years = filter_years(all_capex_years, 2011, 2013)

    # Step 3: For each target year, obtain the 4 quarterly CAPEX figures and sum them.
    annual_capex: List[float] = []
    for yr in target_years:
        quarterly_values = fetch_quarterly_metric(yr, "CAPEX")  # TOOL CALL ② (per year)
        annual_total = sum_quarters(quarterly_values)            # TOOL CALL ③ (per year)
        annual_capex.append(annual_total)

    # Step 4: Compute the multi-year average rounded to one decimal place.
    average_capex = compute_average(annual_capex)

    # Step 5: Persist the result so the evaluation harness can validate it.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(str(average_capex))


if __name__ == "__main__":
    main()