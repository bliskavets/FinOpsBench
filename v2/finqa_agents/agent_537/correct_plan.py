import argparse

from tools import calculate_difference_between_series


def main():
    parser = argparse.ArgumentParser(
        description="Solve: Did Apple outperform the S&P Information Technology Index in 2014?"
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # Use the higher-level abstraction that already performs the subtraction
    diff_2014 = calculate_difference_between_series(
        "apple inc .", "s&p information technology index", 2014
    )

    answer = "yes" if diff_2014 > 0 else "no"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
