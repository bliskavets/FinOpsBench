import argparse
from tools import (
    get_rent_obligations_for_period,
    get_sublease_rental_income_for_period,
    calc_percentage,
)


def main(output_path: str) -> None:
    """Compute the portion of 2008 rent obligations covered by sub-lease income.

    The steps follow straightforward finance logic:
    1. Look-up the total rent obligations for the 2008 period.
    2. Look-up the absolute amount of sub-lease rental income for 2008.
    3. Express the second figure as a percentage of the first, rounded to
       one decimal place, because the disclosure table itself is provided
       to one decimal place (e.g. 323.9).
    4. Persist the answer to *output_path* so that the evaluator can read
       it later.
    """

    # Step 1 & 2 – obtain the raw numbers through the abstraction tools
    rent_obligations = get_rent_obligations_for_period("2008")
    sublease_income = get_sublease_rental_income_for_period("2008")

    # Step 3 – compute the percentage string (e.g. "12.6%")
    answer = calc_percentage(sublease_income, rent_obligations, decimals=1)

    # Step 4 – write result for downstream evaluation
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the computed answer")
    args = parser.parse_args()

    main(args.output)
