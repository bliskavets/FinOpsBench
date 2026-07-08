import argparse

# Import the public tools that were defined in tools.py
from tools import get_interest_penalty_liability


def format_answer(value: float) -> str:
    """Format the numeric liability the same way the answer key expects.

    If the value is an integer number of millions (e.g., 0.0 or 3.0) we cast it
    to int first so that 0.0 -> "0" and 3.0 -> "3".  Otherwise we keep the
    decimal representation (e.g., 2.5 -> "2.5").
    """
    if value.is_integer():
        return str(int(value))
    return str(value)


def main():
    parser = argparse.ArgumentParser(
        description="Determine the liability for interest and penalties as of Dec 31, 2017 using provided tools"
    )
    parser.add_argument("--output", required=True, help="Path to save the final answer")
    args = parser.parse_args()

    # Step 1: Retrieve the liability figure for the year 2017 (in millions USD)
    liability_2017 = get_interest_penalty_liability(2017)

    # Step 2: Convert to the expected string representation
    answer_str = format_answer(liability_2017)

    # Step 3: Persist the answer so that the evaluation harness can read it
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
