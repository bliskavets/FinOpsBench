import argparse
from tools import get_noninterest_income_for_year, average_two_numbers

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    # Step 1 – retrieve the relevant numeric facts via the DB-access tool
    inc_2008 = get_noninterest_income_for_year(2008)  # 2.4
    inc_2009 = get_noninterest_income_for_year(2009)  # 7.1

    # Step 2 – compute the arithmetic average via the dedicated helper tool
    avg_income = average_two_numbers(inc_2008, inc_2009)  # (2.4 + 7.1) / 2 = 4.75

    # Step 3 – render as compact string (e.g. "4.75" instead of "4.750000")
    ans_str = ("%f" % avg_income).rstrip("0").rstrip(".")

    # Step 4 – output
    with open(args.output, "w") as f:
        f.write(ans_str)


if __name__ == "__main__":
    main()
