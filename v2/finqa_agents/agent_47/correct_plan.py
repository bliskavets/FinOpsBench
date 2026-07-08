import argparse
from tools import compare_cumulative_returns


def main(output_path: str):
    # Question: Did JPMorgan Chase outperform the KBW Bank Index?
    # We interpret “outperform” as having a higher cumulative total return in the most
    # recent year available (2018 in our synthetic database).

    comparison = compare_cumulative_returns("jpmorgan chase", "kbw bank index", 2018)

    if comparison is None:
        # Data missing – in the context of this task we treat unknown as "no".
        answer = "no"
    else:
        answer = "yes" if comparison == "greater" else "no"

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Determine whether JPMorgan Chase outperformed the KBW Bank Index.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written.")
    args = parser.parse_args()

    main(args.output)