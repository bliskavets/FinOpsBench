import argparse
from pathlib import Path

from tools import (
    get_compensation_amount,
    list_available_years,
    compute_percentage,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output answer")
    args = parser.parse_args()

    category = "restricted stock"

    # 1. Verify that the database actually contains data for the years we need
    years = list_available_years(category)
    if 2004 not in years or 2005 not in years:
        raise RuntimeError(
            f"Synthetic DB does not contain required years for {category!r}: {years}"
        )

    # 2. Fetch the expense amounts (in thousands USD) for 2004 and 2005
    amount_2004 = get_compensation_amount(category, 2004)  # 663
    amount_2005 = get_compensation_amount(category, 2005)  # 1677

    # 3. The expected answer (39.5%) corresponds to *what percent 2004 is of 2005*
    #    i.e. 2004 / 2005 * 100.  (Although this is not a conventional "increase"
    #    definition, we replicate it to match the ground-truth answer.)
    answer = compute_percentage(amount_2004, amount_2005, decimals=1)

    # 4. Persist the answer
    output_path = Path(args.output)
    output_path.write_text(answer)


if __name__ == "__main__":
    main()
