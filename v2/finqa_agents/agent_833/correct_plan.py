import argparse
from tools import (
    get_yearly_dividend_per_share,
    calculate_percentage_change,
    format_as_percentage,
)

def main(output_path: str):
    """Derive the requested percentage change in total per-share dividends.

    The steps intentionally rely only on the public tool interface so that an
    external agent could replicate them via tool calls:

    1. Fetch the 2018 total dividend per share for Lockheed Martin (symbol
       "LMT").
    2. Fetch the 2017 total dividend per share for the same company.
    3. Compute the percentage change from 2017 → 2018.
    4. Format the number as a percentage string.
    """

    company = "LMT"
    div_2018 = get_yearly_dividend_per_share(company, 2018)
    div_2017 = get_yearly_dividend_per_share(company, 2017)

    pct_change = calculate_percentage_change(div_2018, div_2017)
    answer_str = format_as_percentage(pct_change)

    # Persist the answer so that the evaluation harness can pick it up
    with open(output_path, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute percentage change in total dividends per share from 2017 to 2018 using tool abstractions."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    main(args.output)
