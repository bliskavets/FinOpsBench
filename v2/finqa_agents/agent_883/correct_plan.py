import argparse

from tools import fetch_metric_amount, compute_percentage_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the computed answer")
    args = parser.parse_args()

    # Step 1: Retrieve the figures we need via the database abstraction tools
    total_deposits_2017 = fetch_metric_amount(year=2017, metric="total_deposits")
    total_deposits_2016 = fetch_metric_amount(year=2016, metric="total_deposits")

    # Step 2: Compute the percentage change using the helper tool
    answer = compute_percentage_change(new_value=total_deposits_2017, old_value=total_deposits_2016)

    # Step 3: Persist the answer for the grader
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()