import argparse

from tools import get_metric_amount_for_year, calculate_percentage_growth


def main():
    # Metric we are interested in
    metric_name = "total operating revenues"

    # Retrieve amounts for the two years of interest
    amt_2013 = get_metric_amount_for_year(metric_name, 2013)
    amt_2014 = get_metric_amount_for_year(metric_name, 2014)

    # Compute growth rate (2014 relative to 2013)
    answer = calculate_percentage_growth(amt_2013, amt_2014)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute 2014 rate of increase in total operating revenues using tools.")
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as f:
        f.write(result)
