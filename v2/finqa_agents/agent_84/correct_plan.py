import argparse
from tools import get_company_sales_for_year


def calculate_percentage_difference(bigger: float, smaller: float) -> str:
    """Return how much bigger the first amount is compared with the second one.

    The result is formatted as a percentage string without trailing decimals
    when the fraction is an integer (e.g. 870%).
    """
    percentage = (bigger / smaller - 1) * 100
    if percentage.is_integer():
        percentage = int(percentage)
    return f"{percentage}%"


def main():
    parser = argparse.ArgumentParser(description="Compute how much bigger Firth Rixson 2014 sales are compared with Tital.")
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # Step 1 – retrieve the individual sales figures from the database via the tools
    firth_rixson_sales_2014 = get_company_sales_for_year("Firth Rixson", 2014)
    tital_sales_2014 = get_company_sales_for_year("Tital", 2014)

    # Step 2 – compute the relative difference
    answer = calculate_percentage_difference(firth_rixson_sales_2014, tital_sales_2014)

    # Step 3 – save the answer so that the evaluation script can pick it up
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
