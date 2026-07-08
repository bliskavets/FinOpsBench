import argparse
from tools_augmented import (
    list_years,
    find_year_id,
    list_period_codes,
    get_period_id,
    get_price_for_year_period,
    compute_average,
)

def main():
    parser = argparse.ArgumentParser(description="Execute the correct multi-step plan on the augmented DB")
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Confirm the calendar year we need is present in the dimension table
    # ------------------------------------------------------------------
    target_year = 2012
    available_years = list_years()
    if target_year not in available_years:
        raise RuntimeError(f"Year {target_year} not found in database; cannot continue.")

    # ------------------------------------------------------------------
    # 2. Resolve surrogate keys for the year and both purchase periods
    # ------------------------------------------------------------------
    year_id = find_year_id(target_year)

    # The database stores two purchase-periods codes: H1 and H2.  We will
    # discover the codes programmatically so the plan keeps working even if
    # additional periods are introduced in a future schema revision.
    period_codes = [code for code, _ in list_period_codes()]
    desired_codes = [c for c in ("H1", "H2") if c in period_codes]
    if len(desired_codes) != 2:
        raise RuntimeError("Expected both H1 and H2 period codes to exist.")

    period_ids = [get_period_id(code) for code in desired_codes]

    # ------------------------------------------------------------------
    # 3. Fetch the purchase price for each (year, period) pair
    # ------------------------------------------------------------------
    prices = [get_price_for_year_period(year_id, pid) for pid in period_ids]

    # ------------------------------------------------------------------
    # 4. Compute the arithmetic mean of the two prices
    # ------------------------------------------------------------------
    avg_price = compute_average(prices)

    answer = f"{avg_price:.2f}"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()