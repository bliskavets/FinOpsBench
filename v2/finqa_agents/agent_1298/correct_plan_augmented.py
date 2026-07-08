import argparse

from tools_augmented import (
    get_dividends_for_year,
    filter_dividend_by_source,
    calculate_ratio,
)


def solve_question(target_year: int = 2002) -> float:
    """Derive the answer following a multi-hop reasoning chain that relies on
    the *augmented* tool-set.

    Steps
    -----
    1. Retrieve *all* dividend entries that belong to `target_year`.
    2. Isolate the amounts that correspond to the two relevant sources:
         • consolidated subsidiaries
         • affiliates accounted for by the equity method
    3. Compute the ratio subsidiaries ÷ affiliates rounded to one decimal
       place – this matches what the original QA pair called the “average”.
    """
    # 1. Pull every dividend record for the chosen fiscal year.
    dividends_list = get_dividends_for_year(target_year)

    # 2. Extract the specific figures we care about.
    subsidiaries_amount = filter_dividend_by_source(dividends_list, "subsidiaries")
    affiliates_amount = filter_dividend_by_source(dividends_list, "affiliates")

    # 3. Calculate the required ratio, rounded to one decimal place.
    answer = calculate_ratio(subsidiaries_amount, affiliates_amount, precision=1)
    return answer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the plain answer will be written")
    args = parser.parse_args()

    result = solve_question()

    # Write result as a simple string so that evaluation scripts can compare
    # easily without JSON parsing.
    with open(args.output, "w") as f:
        f.write(str(result))


if __name__ == "__main__":
    main()
