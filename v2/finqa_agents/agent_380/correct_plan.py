import argparse
from tools import get_new_asbestos_cases_filed, get_total_asbestos_cases


def main():
    parser = argparse.ArgumentParser(description="Compute 2010 percentage of new asbestos cases versus total cases using provided tools.")
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    # Step 1: fetch individual figures via tools (two-hop path)
    new_cases_2010 = get_new_asbestos_cases_filed(2010)
    total_cases_2010 = get_total_asbestos_cases(2010)

    # Step 2: calculate the percentage
    percentage = (new_cases_2010 / total_cases_2010) * 100
    answer = f"{percentage:.1f}%"

    # Step 3: store the result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()