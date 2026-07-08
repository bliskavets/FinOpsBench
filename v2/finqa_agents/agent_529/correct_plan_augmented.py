import argparse

# Import the richer set of tools that operate on the *augmented* database
from tools_augmented import (
    map_ticker_to_series_name,
    get_year_end_value,
    compute_difference,
    compute_ratio,
)


# ---------------------------------------------------------------------------
# Rationale / Plan (commented)
# ---------------------------------------------------------------------------
# 1. Translate the friendly labels ("citi", "sp500") to the canonical series
#    names that are stored in the augmented DB.  (1 tool call each)
# 2. Fetch the year-end values for both series for 2010 (baseline) and 2013
#    (target).  (2 × 2 = 4 tool calls)
# 3. Calculate the absolute growth for each index between the two years with
#    compute_difference().  (2 tool calls)
# 4. Derive the ratio of those growth figures with compute_ratio().  (1 call)
# 5. Format the answer to three decimal places and strip the leading 0 to match
#    the required output style (e.g., ".185").
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    BASE_YEAR = 2010
    TARGET_YEAR = 2013

    # ------------------------------------------------------------------
    # 1) Map tickers to canonical series names
    # ------------------------------------------------------------------
    citi_series = map_ticker_to_series_name("citi")
    sp500_series = map_ticker_to_series_name("sp500")

    # ------------------------------------------------------------------
    # 2) Retrieve year-end cumulative return values
    # ------------------------------------------------------------------
    citi_base_val = get_year_end_value(citi_series, BASE_YEAR)
    citi_target_val = get_year_end_value(citi_series, TARGET_YEAR)

    sp_base_val = get_year_end_value(sp500_series, BASE_YEAR)
    sp_target_val = get_year_end_value(sp500_series, TARGET_YEAR)

    # ------------------------------------------------------------------
    # 3) Compute absolute growth figures
    # ------------------------------------------------------------------
    citi_growth = compute_difference(citi_target_val, citi_base_val)
    sp500_growth = compute_difference(sp_target_val, sp_base_val)

    # ------------------------------------------------------------------
    # 4) Compute the ratio of the two growth numbers
    # ------------------------------------------------------------------
    ratio = compute_ratio(citi_growth, sp500_growth)

    # ------------------------------------------------------------------
    # 5) Format and persist the answer
    # ------------------------------------------------------------------
    answer = f"{ratio:.3f}".lstrip("0")  # e.g., ".185"

    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
