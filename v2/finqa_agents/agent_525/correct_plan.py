import argparse
from tools import get_rent_expense, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Gather data for the two comparison years via the provided
    #         abstraction layer (tools.py). The agent and any external
    #         caller are not allowed direct DB access.
    # ------------------------------------------------------------------
    rent_2014 = get_rent_expense(2014)  # in millions USD
    rent_2015 = get_rent_expense(2015)  # in millions USD

    # ------------------------------------------------------------------
    # Step-2: Compute the year-over-year percentage change using the tool-
    #         level helper so that *all* math logic lives behind the same
    #         abstraction we expect the future agent to employ.
    # ------------------------------------------------------------------
    pct_change_raw = calculate_percentage_change(rent_2014, rent_2015)

    # Round to the nearest whole percent to match reporting convention
    pct_change_rounded = int(round(pct_change_raw))
    final_answer = f"{pct_change_rounded}%"

    # ------------------------------------------------------------------
    # Step-3: Persist the answer for the test harness.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(final_answer)


if __name__ == "__main__":
    main()