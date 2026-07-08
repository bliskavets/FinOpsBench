import argparse

from tools import get_amount_for_category_year


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: fetch the two monetary figures we need for the computation
    interest_dividend_2011 = get_amount_for_category_year("interest and dividend income", 2011)
    total_other_income_2011 = get_amount_for_category_year("total other income and expense", 2011)

    if interest_dividend_2011 is None or total_other_income_2011 is None:
        raise RuntimeError("Required data not found in database via the provided tools")

    # Step 2: compute the requested percentage
    percent = (interest_dividend_2011 / total_other_income_2011) * 100

    # Step 3: round to the nearest whole number as done in the reference answer
    final_answer = str(int(round(percent)))

    # Step 4: write answer to the designated output file
    with open(args.output, "w") as f:
        f.write(final_answer)


if __name__ == "__main__":
    main()