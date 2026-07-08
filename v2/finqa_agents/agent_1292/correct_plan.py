import argparse

from tools import get_metric_amount_for_year, calculate_change


def main():
    parser = argparse.ArgumentParser(description="Compute the required financial change using available tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    metric_name = "carrying amount reported on the consolidated balance sheet"

    # Step 1: fetch the two relevant values via the database abstraction tool
    value_2009 = get_metric_amount_for_year(metric_name, 2009)
    value_2008 = get_metric_amount_for_year(metric_name, 2008)

    # Step 2: compute the change using the arithmetic tool
    change = calculate_change(value_2009, value_2008)

    # Step 3: persist the answer
    with open(args.output, "w") as f:
        f.write(str(change))


if __name__ == "__main__":
    main()