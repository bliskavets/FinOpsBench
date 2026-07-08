import argparse
from tools import (
    get_declared_dividends,
    get_paid_dividends,
    calculate_ratio,
    ratio_to_percentage,
    format_percentage,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step-1: gather the raw data for 2004 via the provided tools
    declared_2004 = get_declared_dividends(2004)
    paid_2004 = get_paid_dividends(2004)

    # Step-2: compute the paid/declared ratio
    ratio = calculate_ratio(paid_2004, declared_2004)

    # Step-3: convert ratio to a percentage value on a 0–100 scale
    pct_value = ratio_to_percentage(ratio)

    # Step-4: turn the numeric percentage into the required string format
    answer = format_percentage(pct_value)

    # Persist the final answer so the evaluation script can pick it up
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

    # Also return the answer in case the script is imported and called programmatically
    return answer

if __name__ == "__main__":
    main()
