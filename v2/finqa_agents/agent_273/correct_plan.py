import argparse

from tools import fetch_cumulative_return, is_first_value_greater


def solve_question():
    """Return the answer ("yes" or "no") to whether Apple outperformed the
    S&P Information Technology Index in September 2018.
    
    The reasoning chain is intentionally split into two tool calls:
      1. Fetch each cumulative return separately by calling `fetch_cumulative_return`.
      2. Compare the two values using `is_first_value_greater`.
    """
    # Step 1: obtain the required numeric values from the database via the tool
    apple_return = fetch_cumulative_return("apple inc .", "september2018")
    it_index_return = fetch_cumulative_return("s&p information technology index", "september2018")

    # Step 2: determine if Apple outperformed using the comparison tool
    apple_outperformed = is_first_value_greater(apple_return, it_index_return)

    # Translate boolean into the required textual answer
    return "yes" if apple_outperformed else "no"


def main():
    parser = argparse.ArgumentParser(description="Compute the correct answer for the Apple vs. S&P IT question.")
    parser.add_argument("--output", required=True, help="File where the answer string will be written")
    args = parser.parse_args()

    answer = solve_question()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":  # pragma: no cover
    main()
