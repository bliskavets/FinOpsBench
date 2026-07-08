import argparse

from tools import (
    get_dividend_from_subsidiaries,
    get_dividend_from_affiliates,
    calculate_subsidiary_to_affiliate_ratio,
)


def solve_question(year: int = 2002) -> float:
    """Follow the multi-step reasoning chain required to obtain the answer.

    1. Fetch the dividend received from consolidated subsidiaries for the
       requested *year* (in millions).
    2. Fetch the dividend received from affiliates accounted for by the equity
       method for the same *year* (in millions).
    3. Compute the ratio subsidiaries ÷ affiliates and round it to one decimal
       place – this is what the author of the original QA pair called the
       "average".
    """
    subs_div = get_dividend_from_subsidiaries(year)
    aff_div = get_dividend_from_affiliates(year)

    ratio = calculate_subsidiary_to_affiliate_ratio(subs_div, aff_div, precision=1)
    return ratio


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    answer = solve_question()

    # write as plain string so that downstream evaluation can compare easily
    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
