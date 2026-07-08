import argparse
from tools import fetch_metric_value, compute_ratio


def main():
    parser = argparse.ArgumentParser(description="Calculate the ratio of the change in estimate for 2009 to 2008.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # Step 1: Retrieve the needed numbers from the database via the provided tool abstraction.
    change_2009 = fetch_metric_value("change in estimate", 2009)
    change_2008 = fetch_metric_value("change in estimate", 2008)

    # Step 2: Compute the ratio using the generic math helper.
    ratio = compute_ratio(change_2009, change_2008, precision=2)

    # Step 3: Persist the result for the evaluation harness.
    with open(args.output, "w") as f:
        f.write(str(ratio))


if __name__ == "__main__":
    main()