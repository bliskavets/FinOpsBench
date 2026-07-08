import argparse
from tools import get_staff_count_for_year, compute_percentage_change


def main():
    parser = argparse.ArgumentParser(description="Compute percentage change in staff number for 2013 vs 2012 using provided tools.")
    parser.add_argument("--output", required=True, help="File where the calculated answer will be written.")
    args = parser.parse_args()

    # 1. Retrieve staff numbers for the two relevant fiscal years
    staff_2013 = get_staff_count_for_year(2013)
    staff_2012 = get_staff_count_for_year(2012)

    # 2. Calculate the percentage change using the utility tool
    answer = compute_percentage_change(staff_2013, staff_2012)

    # 3. Persist the answer
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()