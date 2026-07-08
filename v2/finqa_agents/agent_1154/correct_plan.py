import argparse
from tools import (
    get_liability_amount_by_category,
    get_total_regulatory_liabilities,
    compute_percentage,
)


def main(output_path: str):
    # 1. Gather the two numeric pieces we need for the computation.
    #    a) removal-costs figure for 2015
    #    b) total regulatory liabilities for 2015
    year = 2015
    removal_category = "removal costs recovered through rates"

    removal_amount = get_liability_amount_by_category(year, removal_category)
    total_liabilities = get_total_regulatory_liabilities(year)

    if removal_amount is None or total_liabilities is None:
        raise ValueError("Required data not found in the database; cannot proceed.")

    # 2. Convert to percent with a single decimal as demanded by the question.
    percent_value = compute_percentage(removal_amount, total_liabilities, ndigits=1)

    # 3. Format exactly as in the ground-truth answer (e.g., "77.4%")
    answer = f"{percent_value}%"

    # 4. Persist result so the evaluation harness can pick it up.
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()
    main(args.output)
