import argparse
from tools import get_amount_for_item_year, calculate_average


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step-1: Gather the two required figures through the provided abstraction layer (tools).
    amt_2014 = get_amount_for_item_year("short-term borrowings", 2014)
    amt_2013 = get_amount_for_item_year("short-term borrowings", 2013)

    # Step-2: Compute the average using the helper util so that rounding is handled consistently.
    avg_value = calculate_average([amt_2014, amt_2013])  # returns rounded to 2 decimals

    # Step-3: Convert to string exactly as produced by calculate_average (which is already rounded).
    answer_str = f"{avg_value:.2f}"

    # Step-4: Persist the answer so the evaluation harness can read it.
    with open(args.output, "w") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()