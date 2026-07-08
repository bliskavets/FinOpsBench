import argparse
from tools import get_average_spot_rate, calculate_percentage_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored")
    args = parser.parse_args()

    # Step 1 – retrieve the needed data via the public tools
    spot_2015 = get_average_spot_rate(2015)
    spot_2016 = get_average_spot_rate(2016)

    # Sanity-check: both years must exist in the dataset
    if spot_2015 is None or spot_2016 is None:
        raise RuntimeError("Missing spot-rate information for 2015 or 2016 in the database.")

    # Step 2 – compute the percentage change using the helper tool
    answer = calculate_percentage_change(spot_2015, spot_2016)

    # Step 3 – persist the answer so that the evaluation harness can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
