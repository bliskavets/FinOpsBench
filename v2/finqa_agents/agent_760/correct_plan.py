import argparse
from tools import get_vested_award_fair_value, add_numbers


def main():
    """Derive the required answer using only the approved tools.

    Question restatement (for developer reasoning only; not printed):
        "What was the total fair value of incentive/performance unit share and
        restricted stock/unit awards vested during 2013 and 2012 in millions?"
    Approach:
        1. Retrieve 2013 figure with get_vested_award_fair_value.
        2. Retrieve 2012 figure with the same tool.
        3. Sum the two numbers with add_numbers.
        4. Write the result to the designated output file.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # Step 1 & 2: fetch individual fair-value numbers via the database-backed tool
    value_2013 = get_vested_award_fair_value(2013)
    value_2012 = get_vested_award_fair_value(2012)

    # Step 3: add them together using the arithmetic helper tool
    total_value = add_numbers(value_2013, value_2012)

    # Convert to an integer if the sum happens to be a whole number like 118.0
    if total_value.is_integer():
        final_answer = str(int(total_value))
    else:
        final_answer = str(total_value)

    # Step 4: persist answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(final_answer)


if __name__ == "__main__":
    main()
