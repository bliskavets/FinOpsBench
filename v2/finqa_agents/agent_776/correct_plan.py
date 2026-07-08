import argparse
from tools import list_available_bonus_depreciation_years, get_bonus_depreciation_rate


def solve_question() -> str:
    """Follow a simple two-hop plan using the available tools.

    Plan:
    1. Discover which years have bonus-depreciation data (list_available_bonus_depreciation_years).
    2. Identify the year 2012 from that list (the question asks about 2012 capital additions).
    3. Retrieve the bonus-depreciation rate for 2012 (get_bonus_depreciation_rate).
    4. Format it with a trailing percent sign and return it as the final answer.
    """

    # Step 1 – discover the years present in the DB
    years = list_available_bonus_depreciation_years()

    # Step 2 – ensure 2012 data exist
    target_year = 2012
    if target_year not in years:
        raise ValueError("Year 2012 not found in bonus-depreciation data.")

    # Step 3 – fetch the actual rate
    rate = get_bonus_depreciation_rate(target_year)

    # Step 4 – format the answer
    return f"{rate}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    answer = solve_question()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()