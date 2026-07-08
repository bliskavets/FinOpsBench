import argparse

from tools import (
    get_total_current_liabilities,
    calculate_percentage_change,
)


def main(output_path: str):
    """Follow the reasoning chain using only the provided tools."""
    # 1. Fetch the data we need from the synthetic database via the abstraction tools
    liab_2007 = get_total_current_liabilities(2007)  # value in millions USD
    liab_2006 = get_total_current_liabilities(2006)

    # 2. Compute the percentage change (2006 ➜ 2007)
    pct_change = calculate_percentage_change(liab_2007, liab_2006)  # already rounded to 1 decimal

    # 3. Produce the formatted answer string (include the percent sign)
    answer = f"{pct_change:.1f}%"

    # 4. Persist the answer so the evaluation harness can read it
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Execute the correct plan to solve the task.")
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    main(args.output)
