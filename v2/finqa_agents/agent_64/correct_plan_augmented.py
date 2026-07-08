import argparse
from tools_augmented import (
    resolve_entity_id,
    get_fiscal_year_end,
    get_cumulative_value_by_id,
    calculate_return_percentage,
    calculate_outperformance,
)

# ---------------------------------------------------------------------------
# The augmented correct-plan script mirrors the multi-hop reasoning that an
# agent must perform when it has access only to the *tools_augmented* API.
# It purposefully works with entity *IDs* and the *calendar* helper instead
# of hard-coding any dates or values – every numerical fact is fetched from
# the synthetic database through tool calls.
# ---------------------------------------------------------------------------

def main(output_path: str):
    """Compute how much Apple Inc. out-performed the S&P 500 Index between
    fiscal-year-ends 2008-09-30 and 2013-09-30 and persist the formatted
    answer to *output_path*.
    """

    # ------------------------------------------------------------
    # 1. Resolve human-readable names to their numeric entity_id's
    # ------------------------------------------------------------
    apple_id = resolve_entity_id("apple inc.")
    sp500_id = resolve_entity_id("s&p 500 index")

    if apple_id is None or sp500_id is None:
        raise ValueError("Could not resolve one of the required entity names to an ID.")

    # ------------------------------------------------------------
    # 2. Determine the fiscal year-end dates for the 6-year window
    # ------------------------------------------------------------
    start_date = get_fiscal_year_end(2008)  # -> "2008-09-30"
    end_date   = get_fiscal_year_end(2013)  # -> "2013-09-30"

    # ------------------------------------------------------------
    # 3. Pull cumulative total-return values for both entities
    # ------------------------------------------------------------
    apple_start_val = get_cumulative_value_by_id(apple_id, start_date)
    apple_end_val   = get_cumulative_value_by_id(apple_id, end_date)

    sp500_start_val = get_cumulative_value_by_id(sp500_id, start_date)
    sp500_end_val   = get_cumulative_value_by_id(sp500_id, end_date)

    # ------------------------------------------------------------
    # 4. Convert cumulative values to total return percentages
    # ------------------------------------------------------------
    apple_return_pct = calculate_return_percentage(apple_start_val, apple_end_val)
    sp500_return_pct = calculate_return_percentage(sp500_start_val, sp500_end_val)

    # ------------------------------------------------------------
    # 5. How much did Apple *out-perform* the S&P 500?
    # ------------------------------------------------------------
    outperformance_pct = calculate_outperformance(apple_return_pct, sp500_return_pct)

    # ------------------------------------------------------------
    # 6. Format the answer exactly as expected by the evaluation
    # ------------------------------------------------------------
    answer_str = f"{int(outperformance_pct)}%"  # e.g. "270%"

    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Augmented correct-plan script: compute Apple vs. S&P 500 out-performance."
    )
    parser.add_argument("--output", required=True, help="File where the answer should be written.")
    args = parser.parse_args()

    main(args.output)
