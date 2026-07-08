import argparse

from tools import get_discount_rate, calculate_percentage_change, format_percentage


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Step 1: retrieve individual rates via tools
    rate_2011 = get_discount_rate(2011, "pension")
    rate_2010 = get_discount_rate(2010, "pension")

    # Step 2: compute the percentage change
    pct_change = calculate_percentage_change(rate_2011, rate_2010)

    # Step 3: format to a one-decimal percentage string
    answer = format_percentage(pct_change, decimals=1)

    # Persist answer so the grader can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
