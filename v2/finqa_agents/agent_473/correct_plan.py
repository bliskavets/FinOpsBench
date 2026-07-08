import argparse

# Import the high-level helper tools created in tools.py
from tools import (
    get_shares_added_by_event_keyword,
    get_year_end_outstanding_shares,
)


def compute_percentage() -> str:
    """Return the Technoguide acquisition percentage of shares outstanding.

    Steps (all through tools):
      1. Pull how many shares were added because of the Technoguide acquisition.
      2. Pull how many total shares were outstanding at the end of 2002.
      3. Compute shares_added / total_outstanding * 100 and round to one decimal
         place – the format required by the expected answer.
    """

    shares_added = get_shares_added_by_event_keyword("Technoguide")
    denominator = get_year_end_outstanding_shares(2002)

    if denominator == 0:
        raise ValueError("Year-end outstanding shares is zero; cannot compute percentage.")

    percentage = shares_added / denominator * 100
    # Round to one decimal place, then format as a string with a trailing percent sign
    return f"{round(percentage, 1)}%"



def main():
    parser = argparse.ArgumentParser(
        description="Derive the answer using the provided high-level tools."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    answer = compute_percentage()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
