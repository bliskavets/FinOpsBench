import argparse
import os

# Import the high-level abstractions ("tools") that were defined in step 3
from tools import (
    get_share_award_fair_value,
    calculate_percentage_change,
)

def main():
    parser = argparse.ArgumentParser(description="Compute correct answer using tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1. Retrieve the weighted-average grant-date fair values for 2006 and 2007
    fair_value_2006 = get_share_award_fair_value(2006)
    fair_value_2007 = get_share_award_fair_value(2007)

    # 2. Calculate the percentage change from 2006 to 2007
    pct_change = calculate_percentage_change(fair_value_2006, fair_value_2007)

    # 3. Format the answer with one decimal place followed by a percent sign
    answer = f"{pct_change:.1f}%"

    # 4. Persist the answer to the requested path
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
