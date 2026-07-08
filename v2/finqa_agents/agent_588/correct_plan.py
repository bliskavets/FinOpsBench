import argparse

# Import tools that encapsulate DB access & business logic
from tools import percent_higher_with_exclusion


def main():
    """Compute the requested percentage and write it to the output file."""

    parser = argparse.ArgumentParser(description="Derive percentage increase in AOCI without unrecognized costs.")
    parser.add_argument("--output", required=True, help="File path to write the final answer.")
    args = parser.parse_args()

    # We only need the 2008 fiscal year for this question.
    pct = percent_higher_with_exclusion(2008)

    # Financial answers are normally expressed with a trailing percent sign.
    answer_str = f"{pct}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()