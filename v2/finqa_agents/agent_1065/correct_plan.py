import argparse
from tools import get_expected_return_range, compute_average_rate


def main():
    parser = argparse.ArgumentParser(description="Compute the average expected return rate for international pension plans (fiscal 2013).")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # Step 1: Fetch the expected return range for the international plans in fiscal 2013
    low_rate, high_rate = get_expected_return_range("International", 2013)

    # Step 2: Compute the average of the two rates
    answer = compute_average_rate(low_rate, high_rate)

    # Step 3: Persist the answer so the evaluator can read it later
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
