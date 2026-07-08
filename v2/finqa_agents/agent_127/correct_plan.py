import argparse

from tools import get_beginning_allowance_for_year, percentage_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer should be written")
    args = parser.parse_args()

    # Step 1: fetch the beginning-of-year allowance figures for 2008 and 2009
    allowance_2008 = get_beginning_allowance_for_year(2008)
    allowance_2009 = get_beginning_allowance_for_year(2009)

    # Step 2: compute the percentage change from 2008 → 2009
    answer = percentage_change(allowance_2008, allowance_2009)

    # Step 3: persist the result so the evaluation harness can read it later
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
