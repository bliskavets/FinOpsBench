import argparse
from tools import (
    list_years_2012_to_2016,
    fetch_joint_venture_debt,
    get_label_after_2016,
    sum_numbers,
    subtract,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # 1. Gather the labels for 2012-2016.
    years_2012_to_2016 = list_years_2012_to_2016()

    # 2. Fetch the debt amounts for each of those years.
    five_year_amounts = [fetch_joint_venture_debt(year) for year in years_2012_to_2016]

    # 3. Sum the five yearly amounts.
    total_2012_through_2016 = sum_numbers(five_year_amounts)

    # 4. Obtain the label that represents the period after 2016 ("thereafter").
    thereafter_label = get_label_after_2016()

    # 5. Fetch the debt amount for the post-2016 period.
    amount_after_2016 = fetch_joint_venture_debt(thereafter_label)

    # 6. Compute the required difference.
    difference = subtract(total_2012_through_2016, amount_after_2016)

    # 7. Write the answer as a string.
    with open(args.output, "w") as f:
        f.write(str(difference))

if __name__ == "__main__":
    main()