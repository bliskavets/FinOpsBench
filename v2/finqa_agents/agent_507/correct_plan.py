import argparse
from tools import get_facility_count_for_region, get_total_facility_count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written.")
    args = parser.parse_args()

    # 1. Obtain the number of EU facilities via the dedicated tool.
    eu_facilities = get_facility_count_for_region("EU")

    # 2. Obtain the global total of facilities.
    total_facilities = get_total_facility_count()

    # 3. Compute the percentage share (1 decimal place, as in the disclosed report).
    percentage = round(eu_facilities / total_facilities * 100, 1)
    answer = f"{percentage}%"

    # 4. Persist the answer.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()