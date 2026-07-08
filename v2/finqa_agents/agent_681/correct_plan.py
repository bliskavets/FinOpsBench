import argparse

from tools import (
    get_investing_cash_flow,
    calculate_percentage_change,
    format_as_percentage,
)


def main():
    parser = argparse.ArgumentParser(description="Compute the required percentage change using available tools.")
    parser.add_argument(
        "--output", required=True, help="Path to the output file where the final answer will be written."
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1: Retrieve the absolute magnitude of the net investing cash
    #         flows for 2010 and 2009 using the high-level DB abstraction
    #         tool.
    # ------------------------------------------------------------------
    investing_2010 = get_investing_cash_flow(2010)  # -> 4.2 (billions USD)
    investing_2009 = get_investing_cash_flow(2009)  # -> 3.2 (billions USD)

    # ------------------------------------------------------------------
    # STEP 2: Compute the percentage change (new – old) / old * 100.
    # ------------------------------------------------------------------
    percent_change = calculate_percentage_change(investing_2010, investing_2009)

    # ------------------------------------------------------------------
    # STEP 3: Format the numeric result as a percentage string with two
    #         decimal places so it matches the expected answer format.
    # ------------------------------------------------------------------
    answer = format_as_percentage(percent_change, decimals=2)

    # ------------------------------------------------------------------
    # STEP 4: Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()