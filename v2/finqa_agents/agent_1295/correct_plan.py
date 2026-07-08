import argparse
from pathlib import Path

# Import the public tools we created in step-3
from tools import (
    list_business_segments,
    get_goodwill_balance,
    calculate_percentage_decrease,
    format_as_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=str, required=True)
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Discover available business segments (defensive programming)
    # ------------------------------------------------------------------
    segments = list_business_segments()  # e.g. ["CMG", "IAN"]
    target_segment = "CMG"

    if target_segment not in segments:
        raise RuntimeError(f"Required segment '{target_segment}' not present in DB. Found: {segments}")

    # ------------------------------------------------------------------
    # 2) Retrieve goodwill balances for 2007 and 2009
    # ------------------------------------------------------------------
    balance_2007 = get_goodwill_balance(target_segment, 2007)
    balance_2009 = get_goodwill_balance(target_segment, 2009)

    # ------------------------------------------------------------------
    # 3) Compute percentage decrease
    # ------------------------------------------------------------------
    pct_decrease = calculate_percentage_decrease(balance_2007, balance_2009)

    # ------------------------------------------------------------------
    # 4) Format as human-readable percentage (two decimals)
    # ------------------------------------------------------------------
    answer_str = format_as_percentage(pct_decrease, decimals=2)  # "1.47%"

    # ------------------------------------------------------------------
    # 5) Persist answer for the evaluation harness
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(answer_str)


if __name__ == "__main__":
    main()
